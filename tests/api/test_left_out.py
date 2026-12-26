"""A proven finding that the answer left out is added by code (M105)."""

import pytest

from labpilot.agent import CHANGES, DIFFERENCE, PROBABLE, PROVEN, Finding, Notes, Proof
from labpilot.api import left_out as module
from labpilot.api.left_out import HEAD, MOST_ADDED, left_out, with_left_out
from labpilot.llm import AllFreeTiersExhausted
from labpilot.llm.decisions import Answer
from labpilot.llm.decisions.walk import Decided
from tests.fakes import TRAIN_A, TRAIN_B, investigator, work

A, B = work("A", {"a.py": TRAIN_A}), work("B", {"b.py": TRAIN_B})
CHUNKS = (*A.parts_at(A.whole()), *B.parts_at(B.whole()))


def finding(what: str, **more) -> Finding:
    given = {
        "effect": CHANGES,
        "how": "it learns more slowly",
        "sure": PROVEN,
        "a": Proof(A.whole()[0], "RATE = 0.1"),
        "b": Proof(B.whole()[0], "RATE = 0.5"),
        **more,
    }
    return Finding(DIFFERENCE, what, **given)


@pytest.fixture
def says(monkeypatch):
    """(is it named?, does it belong?) for every finding, by its place."""
    asked = []

    def given(*chances):
        def decide_with(models, text, questions, *, total_seconds):
            asked.append((text, len(questions) // 2))
            answers = {}
            for n, (named, belongs) in enumerate(chances):
                answers[f"named{n}"] = Answer("noul", named)
                answers[f"belongs{n}"] = Answer("noul", belongs)
            return Decided(models[0], answers)

        monkeypatch.setattr(module, "decide_with", decide_with)
        return asked

    return given


def test_only_what_is_not_named_and_belongs_to_the_question_is_added(says):
    says((0.9, 0.9), (0.01, 0.9), (0.01, 0.1))
    notes = Notes(findings=(finding("rate"), finding("decay"), finding("seed")))
    assert [one.what for one in left_out("why?", "The rate.", notes)] == ["decay"]


def test_what_an_earlier_question_found_stays_out(says):
    """A follow-up leaves the old findings out on purpose."""
    asked = says((0.01, 0.9))
    notes = Notes(findings=(finding("old"), finding("new")), earlier=1)
    assert [one.what for one in left_out("and now?", "Yes.", notes)] == ["new"]
    assert asked[0][1] == 1


@pytest.mark.parametrize("weak", [{"sure": PROBABLE}, {"effect": "may change"}])
def test_a_finding_that_is_not_proven_or_changes_little_is_never_added(says, weak):
    asked = says((0.01, 0.9))
    assert left_out("why?", "x", Notes(findings=(finding("rate", **weak),))) == ()
    assert asked == []


def test_the_end_of_an_answer_is_no_second_report(says):
    says(*[(0.01, 0.9)] * 7)
    notes = Notes(findings=tuple(finding(f"point {n}") for n in range(7)))
    assert len(left_out("why?", "x", notes)) == MOST_ADDED


def test_the_added_line_cites_the_real_lines_of_both_sides():
    text = with_left_out("The answer.", [finding("The rate differs.")], CHUNKS)
    assert text.startswith("The answer.\n\n" + HEAD)
    assert 'A: [A-0 "RATE = 0.1"]' in text and 'B: [B-0 "RATE = 0.5"]' in text


def test_a_line_that_the_answer_did_not_read_is_shown_without_a_citation():
    text = with_left_out("The answer.", [finding("The rate differs.")], CHUNKS[:1])
    assert "B: `RATE = 0.5`" in text and "[B-" not in text


def test_without_a_decision_model_the_answer_stays_as_it_is(monkeypatch):
    def nobody(*args, **given):
        raise AllFreeTiersExhausted(())

    monkeypatch.setattr(module, "decide_with", nobody)
    assert left_out("why?", "x", Notes(findings=(finding("rate"),))) == ()
    assert with_left_out("The answer.", (), CHUNKS) == "The answer."


def test_a_whole_question_gets_the_line_that_its_answer_left_out(monkeypatch, says):
    from labpilot.api.answering import Shown, make_answerer
    from labpilot.api.pieces import QuestionPieces
    from labpilot.api.start_facts import StartFacts

    says((0.01, 0.9))
    works = {"A": A, "B": B}

    class Loaded:
        def of(self, a, b):
            return works

    answer = make_answerer(
        investigator(text="Nothing much."),
        lambda a, b: works,
        StartFacts(QuestionPieces(Loaded())),
        Shown(),
    )
    from labpilot.agent import DIFFER, Need

    state = {
        "question": "why?",
        "a": "A-1",
        "b": "B-1",
        "need": Need(True, ("A", "B"), DIFFER),
        "notes": Notes(findings=(finding("The rate differs"),), checked=True),
        "read_all": True,
    }
    text = answer(state).text
    assert text.startswith("Nothing much.") and "The rate differs" in text
