"""Settings that code found become findings, with their real lines (M106)."""

import pytest

from labpilot.agent import (
    CHANGES,
    DIFFERENCE,
    MAY_CHANGE,
    PROBABLE,
    PROVEN,
    Action,
    Case,
    Finding,
)
from labpilot.api.tools import settings_by_code as module
from labpilot.api.tools.compare import CompareTool
from labpilot.api.tools.settings_by_code import rows_of, settings_by_code
from labpilot.llm import AllFreeTiersExhausted
from labpilot.llm.decisions import Answer
from labpilot.llm.decisions.walk import Decided
from labpilot.prompts import SETTING_KINDS
from tests.fakes import FakeModel, work

OPTION = "p.add_argument('--{}', default={})\n"


def case(a: str, b: str) -> Case:
    works = {"A": work("A", {"train.py": a}), "B": work("B", {"train.py": b})}
    return Case("Why is B worse?", works)


def everywhere(given: Case):
    return tuple(p for one in given.works.values() for p in one.whole())


@pytest.fixture
def says(monkeypatch):
    """(is it named?, its kind, does it matter?) for every row."""
    asked = []

    def given(*rows):
        def decide_with(models, text, questions, *, total_seconds):
            asked.append(text)
            answers = {}
            for n, (named, kind, matters) in enumerate(rows):
                answers[f"named{n}"] = Answer("noul", named)
                answers[f"kind{n}"] = Answer("choice", kind, {kind: 0.9})
                answers[f"matters{n}"] = Answer("noul", matters)
            return Decided(models[0], answers)

        monkeypatch.setattr(module, "decide_with", decide_with)
        return asked

    return given


EPOCHS = case(OPTION.format("epochs", 90), OPTION.format("epochs", 300))


def test_a_setting_that_nobody_named_becomes_a_finding_with_both_lines(says):
    says((0.01, "learning", 0.9))
    (one,) = settings_by_code(EPOCHS, everywhere(EPOCHS), ())
    assert "epochs" in one.what and "90" in one.what and "300" in one.what
    assert (one.kind, one.effect, one.sure) == (DIFFERENCE, CHANGES, PROVEN)
    assert one.a.quote == "p.add_argument('--epochs', default=90)"
    assert one.b.quote == "p.add_argument('--epochs', default=300)"
    assert one.how == SETTING_KINDS["learning"][1]


@pytest.mark.parametrize(
    "row",
    [
        (0.9, "learning", 0.9),  # a reading has named it
        (0.01, "learning", 0.3),  # it belongs to another part
        (0.01, "label", 0.9),  # a path or a text changes no result
        (0.01, "seed", 0.9),
    ],
)
def test_what_is_named_or_changes_nothing_is_no_finding(says, row):
    says(row)
    assert settings_by_code(EPOCHS, everywhere(EPOCHS), ()) == ()


def test_a_setting_that_may_matter_is_told_so(says):
    says((0.01, "rule", 0.65))
    assert settings_by_code(EPOCHS, everywhere(EPOCHS), ())[0].effect == MAY_CHANGE


def test_an_option_against_a_default_argument_is_only_probable(says):
    """The script may overwrite the default argument of its helper (BG1, mixup)."""
    says((0.01, "learning", 0.9))
    given = case(OPTION.format("alpha", 0.0), "def mix(x, alpha=1.0):\n    pass\n")
    (one,) = settings_by_code(given, everywhere(given), ())
    assert one.sure == PROBABLE


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("net = Linear(4, 4, bias=False)\n", "class C:\n    bias: bool = True\n"),
        ("def f():\n    size = 3\n", "size = 4\n"),
        ("class N:\n    def f(self):\n        self.step = 1\n", "step = 2\n"),
        ("rate = 0.1\n", "rate = None\n"),  # the real value is set somewhere else
        ("rate = 0.1\n", "rate = 0.10\n"),
    ],
)
def test_a_value_that_is_no_declared_setting_is_never_a_finding(a, b):
    """`bias=False` of one call was compared with the default of a whole network (SM1):
    a difference that does not exist."""
    given = case(a, b)
    assert rows_of(given, everywhere(given)) == []


def test_config_settings_that_are_set_in_a_function_do_count():
    given = case("def c():\n    C.batch_size = 64\n", "batch_size = 12\n")
    assert [r.name_b for r in rows_of(given, everywhere(given))] == ["batch_size"]


def test_only_the_files_of_the_comparison_are_read():
    given = case(OPTION.format("epochs", 90), OPTION.format("epochs", 300))
    assert rows_of(given, given.works["A"].whole()) == []


def test_without_a_decision_model_nothing_is_added(monkeypatch):
    def nobody(*args, **given):
        raise AllFreeTiersExhausted(())

    monkeypatch.setattr(module, "decide_with", nobody)
    assert settings_by_code(EPOCHS, everywhere(EPOCHS), ()) == ()


def test_the_model_hears_what_the_readings_found(says):
    asked = says((0.9, "learning", 0.9))
    settings_by_code(EPOCHS, everywhere(EPOCHS), (Finding(DIFFERENCE, "more epochs"),))
    assert "- more epochs" in asked[0] and "Why is B worse?" in asked[0]


def test_a_comparison_that_no_model_answered_still_tells_the_settings(says):
    says((0.01, "learning", 0.9))
    tool = CompareTool(FakeModel(), lambda works, places: "")
    look = tool.run(Action("compare", places=everywhere(EPOCHS)), EPOCHS)
    assert look.failed, "the readings are still missing, so it is not saved"
    assert "epochs" in look.findings[0].what
    assert "did not work" in look.line
