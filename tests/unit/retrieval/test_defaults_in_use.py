"""A quoted default that another class or the constructor replaces."""

import pytest

from labpilot.retrieval import DefaultsInUse

BASE = """\
class Base:
    def __init__(self, batch: int = 256, seed: int = 1):
        pass

    def fit(self, batch: int = 64):
        pass
"""
CHILD = """\
import base

class Child(base.Base):
    def __init__(self, batch: int = 32, seed: int = 1):
        pass
"""


def replaced(files, source, quote):
    line = files[source].split("\n").index(quote) + 1
    return DefaultsInUse(files).replaced(source, line)


BASE_LINE = "    def __init__(self, batch: int = 256, seed: int = 1):"
FIT_LINE = "    def fit(self, batch: int = 64):"
CHILD_LINE = "    def __init__(self, batch: int = 32, seed: int = 1):"
FILES = {"base.py": BASE, "child.py": CHILD}


def test_the_default_of_a_parent_class_is_replaced_by_the_class_below_it():
    assert replaced(FILES, "base.py", BASE_LINE) == "Child sets batch = 32"


def test_the_class_that_nobody_inherits_from_has_its_own_default():
    assert replaced(FILES, "child.py", CHILD_LINE) == ""


def test_the_constructor_replaces_the_default_of_another_method():
    assert replaced({"base.py": BASE}, "base.py", FIT_LINE) == "Base sets batch = 256"


def test_the_same_value_below_is_no_other_value():
    same = {**FILES, "child.py": CHILD.replace("32", "256")}
    assert replaced(same, "base.py", BASE_LINE) == ""


def test_a_class_with_no_tie_to_the_quoted_one_says_nothing():
    alone = {**FILES, "child.py": CHILD.replace("(base.Base)", "")}
    assert replaced(alone, "base.py", BASE_LINE) == ""


@pytest.mark.parametrize("bases", ["Middle", "Middle[int]", "x.Middle"])
def test_a_class_two_steps_below_counts_too(bases):
    middle = "class Middle(Base):\n    pass\n"
    files = {**FILES, "child.py": CHILD.replace("base.Base", bases), "m.py": middle}
    assert replaced(files, "base.py", BASE_LINE) == "Child sets batch = 32"


def test_at_most_three_classes_are_named():
    many = "".join(
        f"class C{n}(Base):\n    def __init__(self, batch=1{n}):\n        pass\n"
        for n in range(5)
    )
    said = replaced({"base.py": BASE, "many.py": many}, "base.py", BASE_LINE)
    assert said == "C0 sets batch = 10, C1 sets batch = 11, C2 sets batch = 12"


def test_classes_that_inherit_from_each_other_by_name_do_not_hang():
    """Two files may each have a class with the name of the other one's parent."""
    loop = {"a.py": "class A(B):\n    pass\n", "b.py": "class B(A):\n    pass\n"}
    loop["c.py"] = "class C(A):\n    pass\n"
    assert replaced({**FILES, **loop}, "base.py", BASE_LINE) == "Child sets batch = 32"


@pytest.mark.parametrize("text", ["def broken(:\n", ""])
def test_a_file_that_python_cannot_read_is_passed_over(text):
    files = {**FILES, "broken.py": f"{text}# batch"}
    assert replaced(files, "base.py", BASE_LINE) == "Child sets batch = 32"


def test_another_language_is_left_alone():
    assert DefaultsInUse({"a.go": "const batch = 3\n"}).replaced("a.go", 1) == ""
