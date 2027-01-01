"""The weekly check of who is good at which small job (D220)."""

import re

import pytest

from labpilot.llm.decisions import Answer, DecisionModel
from labpilot.llm.decisions.jobs import SEATS, Seat
from labpilot.llm.decisions.models import DEAD, TRUSTED, Known
from labpilot.llm.errors import LLMError
from scripts.routing import job_check
from scripts.routing.job_check import (
    ENOUGH,
    QUESTIONS,
    Said,
    ask_all,
    best_limits,
    conclude,
    load,
    right,
)
from scripts.routing.refused import seat_key

DAY = "2027-01-02"
ONE, TWO, NEW = "one", "two", "new"


def known(model, state=TRUSTED):
    return Known("GOOGLE", model, state, 0.1, "")


def seat(model, share=0.9, job="gate"):
    return Seat(job, "GOOGLE", model, 1, {"same": 0.5}, share, 30, "2026-12-26")


def said(model, good, of=25, job="gate"):
    """`good` right answers of `of`; every wrong one says yes to a no."""
    name = DecisionModel("GOOGLE", model).name
    rows = [Said(str(n), "same", 0.9, n < good) for n in range(of)]
    return {(name, job): rows}


def models(outcome):
    return [s.model for s in outcome.seats]


def test_the_examples_ask_the_words_of_the_app_and_have_both_answers():
    """New words in the app: then the examples have to be made again."""
    wordings = {s.job: s.wording for s in SEATS}
    for job, questions in QUESTIONS.items():
        mine = [example for example in load() if example.job == job]
        assert len(mine) >= ENOUGH
        assert {example.wording for example in mine} == {wordings[job]}
        for name in {name for example in mine for name in example.want}:
            assert name in questions
            wanted = {e.want[name] for e in mine if name in e.want}
            assert wanted == {True, False}, name


# The last line of an example holds what may repeat; for "belongs" every line counts.
TEXTS = {
    "repeats": [e.text.splitlines()[-1] for e in load() if e.job == "repeats"],
    "same_job": [e.text.splitlines()[-1] for e in load() if e.job == "same_job"],
    "belongs": [x for e in load() if e.job == "belongs" for x in e.text.splitlines()],
}


@pytest.mark.parametrize("job", sorted(TEXTS))
def test_an_example_of_the_loop_has_the_finding_or_job_that_is_asked_about(job):
    (question,) = QUESTIONS[job].values()
    (number,) = re.findall(r"(?:finding|job) (\d+)", str(question))[:1]
    numbered = [line for line in TEXTS[job] if line.startswith(f"{number}. ")]
    assert len(numbered) == sum(example.job == job for example in load())


def test_a_clearly_better_model_moves_before_the_other_one():
    given = {**said(ONE, 18), **said(TWO, 25)}
    out = conclude(given, [known(ONE), known(TWO)], DAY, [seat(ONE), seat(TWO)])
    assert models(out) == [TWO, ONE] and out.changed
    assert [s.right for s in out.seats] == [1.0, 0.72]
    assert "the new order is two 100%, one 72%" in out.notes[0]


def test_one_example_more_is_luck_and_changes_nothing():
    given = {**said(ONE, 23), **said(TWO, 25)}
    out = conclude(given, [known(ONE), known(TWO)], DAY, [seat(ONE), seat(TWO)])
    assert models(out) == [ONE, TWO] and not out.changed


def test_too_few_answers_say_nothing():
    given = {**said(ONE, 2, of=ENOUGH - 1), **said(TWO, 25)}
    out = conclude(given, [known(ONE), known(TWO)], DAY, [seat(ONE), seat(TWO)])
    assert models(out) == [ONE, TWO] and out.seats[0].right == 0.9


def test_a_dead_model_loses_its_place_in_every_job():
    seats = [seat(ONE), seat(TWO), seat(ONE, job="places"), seat(TWO, job="places")]
    out = conclude({}, [known(ONE, DEAD), known(TWO)], DAY, seats)
    assert models(out) == [TWO, TWO] and len(out.notes) == 2


def test_a_job_whose_models_are_all_dead_keeps_one_line():
    """Without a line the job would be unknown, and the app would stop."""
    out = conclude({}, [known(ONE, DEAD)], DAY, [seat(ONE)])
    assert models(out) == [ONE]


def test_a_working_model_that_is_as_good_gets_the_last_place_with_its_own_limits():
    name = DecisionModel("GOOGLE", NEW).name
    low = [Said(str(n), "same", 0.3 if n < 15 else 0.1, n < 15) for n in range(25)]
    given = {**said(ONE, 25), (name, "gate"): low}
    out = conclude(given, [known(ONE), known(NEW)], DAY, [seat(ONE)])
    assert models(out) == [ONE, NEW] and 0.1 < out.seats[1].cutoffs["same"] <= 0.3
    assert out.added == [seat_key("gate", "GOOGLE", NEW)]


def test_a_place_that_a_person_deleted_is_not_offered_again():
    given = {**said(ONE, 25), **said(NEW, 25)}
    refused = {seat_key("gate", "GOOGLE", NEW)}
    out = conclude(given, [known(ONE), known(NEW)], DAY, [seat(ONE)], refused)
    assert models(out) == [ONE] and not out.changed


def test_a_weaker_new_model_gets_no_place():
    given = {**said(ONE, 25), **said(NEW, 20)}
    out = conclude(given, [known(ONE), known(NEW)], DAY, [seat(ONE)])
    assert models(out) == [ONE]


def test_an_example_is_right_only_when_all_its_answers_are():
    rows = [Said("1", "a", 0.9, True), Said("1", "b", 0.9, False)]
    assert right(rows, {"a": 0.5, "b": 0.5}) == 0.0
    assert best_limits(rows)["b"] > 0.9


def test_a_call_that_fails_is_left_out(monkeypatch):
    monkeypatch.setitem(QUESTIONS, "gate", {"same": {"type": "noul"}})
    examples = [e for e in load() if e.job == "gate"][:3]

    def ask(model, text, questions, *, timeout):
        if text == examples[1].text:
            raise LLMError("busy")
        return {"same": Answer("noul", 0.9)}

    found = ask_all([DecisionModel("NETLIFY", "jev")], examples, ask, gap=0)
    ((_, rows),) = found.items()
    assert [row.example for row in rows] == [examples[0].id, examples[2].id]


@pytest.mark.parametrize("job", sorted(QUESTIONS))
def test_every_checked_job_is_a_job_of_the_app(job):
    assert job in {s.job for s in SEATS}
    assert job_check.MARGIN > 1 / ENOUGH
