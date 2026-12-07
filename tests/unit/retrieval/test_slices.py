"""+S: the definitions a named file uses from other files of its side (D155)."""

from labpilot.retrieval import Slice, definition_slices
from labpilot.retrieval.slices import resolve

BASE = """\
class BaseTrainer:
    def fit(self, steps=100):
        return steps


def helper(x):
    return x


def unused():
    return 0
"""

TRAIN = """\
from .base import BaseTrainer, helper, unused


class Trainer(BaseTrainer):
    def run(self):
        return helper(1) + helper(2)
"""

FILES = {"pkg/base.py": BASE, "pkg/train.py": TRAIN}


def test_the_parent_class_comes_first_then_the_used_functions():
    found = definition_slices(FILES, ["pkg/train.py"])

    assert [(s.source, s.start, s.end) for s in found] == [
        ("pkg/base.py", 1, 3),
        ("pkg/base.py", 6, 7),
    ]


def test_an_import_the_file_never_uses_is_not_read():
    found = definition_slices(FILES, ["pkg/train.py"])

    assert ("pkg/base.py", 10, 11) not in [(s.source, s.start, s.end) for s in found]


def test_a_file_that_is_named_is_read_whole_so_it_gets_no_slice():
    assert definition_slices(FILES, ["pkg/train.py", "pkg/base.py"]) == ()


def test_the_cap_skips_what_does_not_fit_and_keeps_what_still_fits():
    parent_cost = definition_slices(FILES, ["pkg/train.py"])[0].tokens

    found = definition_slices(FILES, ["pkg/train.py"], cap_tokens=parent_cost - 1)

    assert [s.start for s in found] == [6]  # the parent is too big, helper fits


def test_a_re_export_is_followed_to_the_real_definition():
    files = {
        "pkg/__init__.py": "from .base import BaseTrainer\n",
        "pkg/base.py": BASE,
        "pkg/train.py": (
            "from pkg import BaseTrainer\n\nclass T(BaseTrainer):\n    pass\n"
        ),
    }

    found = definition_slices(files, ["pkg/train.py"])

    assert found == (Slice("pkg/base.py", 1, 3, found[0].tokens),)


def test_an_import_of_a_library_points_to_no_stored_file():
    sources = ["pkg/train.py", "pkg/base.py"]

    assert resolve("pkg/train.py", "torch.nn", 0, sources) is None
    assert resolve("pkg/train.py", "base", 1, sources) == "pkg/base.py"
    assert resolve("pkg/train.py", "pkg.base", 0, sources) == "pkg/base.py"


def test_a_file_that_does_not_parse_or_is_not_python_gives_nothing():
    files = {"a.py": "def (:\n", "b.ipynb": "# %% cell 1 [code]\nx = 1\n"}

    assert definition_slices(files, ["a.py", "b.ipynb"]) == ()
