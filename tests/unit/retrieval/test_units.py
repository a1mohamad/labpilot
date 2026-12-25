import pytest

from labpilot.retrieval import find_unit, lines_of, unit_at, units_of
from labpilot.retrieval.units import blocks_of

PY = """\
import os

RATE = 0.1


class Trainer:
    size = 3

    def __init__(self):
        self.n = 0

    @property
    def rate(self):
        return RATE


def helper():
    return 1
"""


def names(source, text):
    return [unit.name for unit in units_of(source, text)]


def test_python_gives_classes_their_methods_and_functions():
    assert names("t.py", PY) == [
        "Trainer",
        "Trainer.__init__",
        "Trainer.rate",
        "helper",
    ]


def test_a_decorator_belongs_to_its_function():
    rate = find_unit(units_of("t.py", PY), "Trainer.rate")
    assert lines_of(PY, rate.start, rate.end).startswith("    @property")


def test_a_notebook_gives_its_cells_and_the_functions_inside_them():
    text = (
        "# %% cell 1 [markdown]\n# Title\n"
        "# %% cell 2 [code]\n!pip x\ndef f():\n    return 1"
    )
    found = units_of("n.ipynb", text)
    assert [unit.name for unit in found] == ["cell 1", "cell 2", "f"]
    assert (found[2].start, found[2].end) == (5, 6)


def test_go_gives_the_receiver_in_front_of_a_method():
    text = (
        "type Key struct {\n}\n\nfunc (k *Key) Period() int {\n\treturn 30\n}\n"
        "\nfunc New() {\n}"
    )
    assert names("a.go", text) == ["Key", "Key.Period", "New"]


def test_a_text_gives_its_sections_up_to_the_next_title():
    text = "# Paper\nhello\n\n4.2 Optimizer\nWe use Adam.\n5. Results\n0.85"
    found = units_of("p.md", text)
    assert [unit.name for unit in found] == ["Paper", "4.2 Optimizer", "5. Results"]
    assert (found[1].start, found[1].end) == (4, 5)


def test_a_line_brings_the_biggest_unit_that_fits():
    assert unit_at(units_of("t.py", PY), PY, 10, 10).name == "Trainer"
    assert (
        unit_at(units_of("t.py", PY), PY, 10, 10, limit=20).name == "Trainer.__init__"
    )


def test_a_line_in_no_unit_brings_the_lines_around_it():
    found = unit_at(units_of("t.py", PY), PY, 3, 3)
    assert found.name == "" and found.holds(3) and found.start == 1


def test_a_name_is_found_by_its_last_part_and_a_section_by_its_title():
    assert find_unit(units_of("t.py", PY), "rate").name == "Trainer.rate"
    assert (
        find_unit(units_of("p.md", "4.2 Optimizer\nx"), "optimizer").name
        == "4.2 Optimizer"
    )
    assert find_unit(units_of("t.py", PY), "nothing_here") is None


def test_broken_python_still_gives_its_functions():
    assert names("b.py", "def ok():\n    return 1\n\ndef broken(:\n    x") == [
        "ok",
        "broken",
    ]


SCRIPT = """\
import os

lr = 0.1
steps = 5
size = 3
seed = 1


def net():
    return 1


if __name__ == "__main__":
    for step in range(steps):
        net()
"""


def test_the_main_block_and_the_top_level_of_a_script_have_a_name():
    # The training loop of a script often stands in no function.
    units = units_of("run.py", SCRIPT)
    assert [unit.name for unit in units] == ["top level", "net", "__main__"]
    assert find_unit(units, "main").name == "__main__"
    assert unit_at(units, SCRIPT, 14, 14).name == "__main__"


def test_a_file_that_only_imports_and_sets_one_value_has_no_top_level_unit():
    assert names("a.py", "import os\n\nRATE = 1\n") == []


def test_the_blocks_of_a_file_hold_every_line_once_and_start_at_functions():
    code = "\n".join(f"def f{n}():\n    return {n}\n" for n in range(40))
    units = units_of("a.py", code)
    blocks = blocks_of(units, code, limit=60)
    assert "\n".join(lines_of(code, b.start, b.end) for b in blocks) == code
    starts = {unit.start for unit in units}
    assert len(blocks) > 5 and all(block.start in starts for block in blocks)
    assert blocks[0].name.startswith("f0, f1")


def test_a_block_is_cut_inside_a_function_that_is_bigger_than_the_limit():
    code = "def f():\n" + "\n".join(f"    x{n} = {n}" for n in range(99))
    blocks = blocks_of(units_of("a.py", code), code, limit=60)
    assert "\n".join(lines_of(code, b.start, b.end) for b in blocks) == code
    assert len(blocks) > 3 and {block.name for block in blocks} == {"f"}


@pytest.mark.parametrize("source", ["paper.md", "notes.txt", "a.pdf", "b.py", "c.go"])
@pytest.mark.parametrize("text", ["", "One plain sentence.", "a\n\nb\n"])
def test_a_text_without_any_unit_has_none_and_still_gives_a_place(source, text):
    # A paper without a heading stopped the whole question with a ValueError.
    assert units_of(source, text) == ()
    place = unit_at((), text, 1, 1)
    assert place.start == 1 and lines_of(text, place.start, place.end) == text
