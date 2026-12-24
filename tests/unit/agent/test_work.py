from labpilot.agent import Work
from labpilot.ingest import Chunk

CODE = (
    "RATE = 0.1\n\n\nclass Net:\n    def forward(self, x):\n        return x * RATE\n"
    "\n\ndef train():\n    return Net()"
)


def chunk(index, text, start, source="src/net.py"):
    end = start + text.count("\n")
    return Chunk(text, source, start, end, "B", "B-1", index)


def work():
    lines = CODE.split("\n")
    first, second = "\n".join(lines[:6]), "\n".join(lines[8:])
    return Work("B", "B-1", [chunk(100, first, 1), chunk(101, second, 9)])


def test_a_chunk_is_widened_to_its_whole_unit():
    b = work()
    inside = chunk(100, "        return x * RATE", 6)
    assert b.of_chunk(inside).name == "Net"


def test_a_place_is_found_by_file_and_name_by_a_short_path_or_by_name_alone():
    b = work()
    for named in (
        "src/net.py::Net.forward",
        "net.py::forward",
        "B net.py · Net.forward",
    ):
        assert b.find(named).name == "Net.forward"
    assert b.find("train").source == "src/net.py"
    assert b.find("net.py").end == 10


def test_an_unknown_place_is_none():
    assert work().find("gone.py::nothing") is None


def test_a_quote_is_placed_where_it_stands_and_a_made_up_one_is_not():
    b = work()
    assert b.quoted("return x * RATE").name == "Net"
    assert b.quoted("return x * SPEED") is None


def test_a_place_gives_back_the_stored_parts_that_hold_it():
    b = work()
    assert [c.chunk_index for c in b.chunks_at([b.find("train")])] == [101]


def test_a_notebook_is_read_without_its_outputs_but_keeps_them_apart():
    text = "# %% cell 1 [code]\nprint(1)\n# --- output ---\nacc 0.91"
    b = Work("B", "B-1", [chunk(0, text, 1, "n.ipynb")])
    assert "0.91" not in b.files["n.ipynb"] and "0.91" in b.full_files["n.ipynb"]
