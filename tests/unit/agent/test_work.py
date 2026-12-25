import pytest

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


def test_the_parts_of_an_answer_are_verbatim_and_hold_the_place():
    b = Work("B", "B-1", [], {"src/net.py": CODE, "other.py": "x = 1"})
    (part,) = b.parts_at([b.find("train")])
    assert part.source == "src/net.py" and "def train():\n    return Net()" in part.text
    assert part.text == "\n".join(CODE.split("\n")[part.start_line - 1 : part.end_line])
    assert b.part_count == 2


def test_a_work_with_its_whole_texts_reads_them_and_not_the_chunks():
    # A piece that stands in two files is stored once, so chunks alone have holes.
    held = chunk(100, "RATE = 0.1", 1)
    whole = Work("B", "B-1", [held], {"src/net.py": CODE})
    assert whole.files["src/net.py"] == CODE and whole.lines_missing == 0
    old = Work("B", "B-1", [held, chunk(101, "def train():", 9)])
    assert old.lines_missing == 7


def test_a_line_that_many_files_share_is_placed_in_the_file_that_was_read():
    same = {f"run{n}.py": "RATE = 0.1\n" for n in range(4)}
    b = Work("B", "B-1", [], same)
    near = (b.find("run2.py"),)
    assert b.quoted("RATE = 0.1", near).source == "run2.py"
    assert b.quoted("RATE = 0.1").source == "run0.py"


def test_a_notebook_is_read_without_its_outputs_but_keeps_them_apart():
    text = "# %% cell 1 [code]\nprint(1)\n# --- output ---\nacc 0.91"
    b = Work("B", "B-1", [chunk(0, text, 1, "n.ipynb")])
    assert "0.91" not in b.files["n.ipynb"] and "0.91" in b.full_files["n.ipynb"]


def test_a_sentence_that_runs_over_several_lines_is_placed_where_it_stands():
    # It was placed at the start of the file, so the answer got the wrong section and
    # said that a proven cause "cannot be verified" (2026-12-25).
    text = (
        "# One\n\nWe say hello.\n\n# Two\n\nThe default\n   floor function is\nused.\n"
    )
    a = Work("A", "A-1", [], {"rfc.md": text})
    place = a.quoted("The default floor function is used.")
    assert place.name == "Two" and "floor function" in a.text(place)


def test_two_lines_that_a_model_joined_are_still_a_proof_by_the_first():
    # A true finding was dropped as made up, because its quote skipped a line.
    b = Work("B", "B-1", [], {"src/net.py": CODE})
    proof = b.proof("def train(): ... return Nothing()")
    assert proof.quote == "def train():" and proof.place.name == "train"
    assert b.proof("def nowhere(): ... pass") is None


@pytest.mark.parametrize(
    ("question", "found"),
    [
        ("Why is my PPO worse?", ["rl/ppo.py"]),
        ("Is the Normalizer or run_epoch wrong?", []),
        ("Is the RunningMean right?", ["rl/ppo.py::RunningMean"]),
        ("what does clip_by_norm do", ["rl/ppo.py::clip_by_norm"]),
        ("Why is the test accuracy of my model low?", []),
        ("PPO, SAC or DQN?", ["rl/ppo.py", "rl/sac.py"]),
    ],
)
def test_what_the_person_names_is_a_place(question, found):
    ppo = "class RunningMean:\n    pass\n\n\ndef clip_by_norm(x):\n    return x\n"
    files = {"rl/ppo.py": ppo, "rl/sac.py": "x = 1", "rl/dqn.py": "y = 1"}
    files |= {"test.py": "z = 1", "model.py": "w = 1"}
    b = Work("B", "B-1", [], files)
    assert [place.name_for_a_model for place in b.called_in(question)] == found


@pytest.mark.parametrize("line", ["=", ")", "x", " ( "])
def test_a_quote_that_every_line_holds_proves_nothing(line):
    assert Work("B", "B-1", (), {"b.py": "x = f(1)"}).proof(line) is None
