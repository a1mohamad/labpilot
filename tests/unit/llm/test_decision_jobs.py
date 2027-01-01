"""The one routing of the decision models: who does which small job (D233)."""

import json

import pytest

from labpilot.llm.decisions import jobs
from labpilot.llm.decisions.jobs import SEATS, Seat, as_text, read, seats_of
from labpilot.llm.decisions.models import DEAD, DECISION_MODELS, TRUSTED, Known
from labpilot.prompts import (
    belongs,
    best_places,
    chat_situation,
    decide,
    gate,
    repeats,
    search_order,
)

# The number of the words that each job sends.
WORDINGS = {
    "clear": decide.CLEAR_VERSION,
    "alone": decide.ALONE_VERSION,
    "need": decide.DECIDE_VERSION,
    "gate": gate.GATE_VERSION,
    "situation": chat_situation.SITUATION_VERSION,
    "search_order": search_order.SEARCH_ORDER_VERSION,
    "places": best_places.BEST_PLACES_VERSION,
    "belongs": belongs.BELONGS_VERSION,
    "repeats": repeats.REPEATS_VERSION,
    "same_job": repeats.SAME_JOB_VERSION,
}


def seat(model="one", **given):
    fields = {
        "job": "x",
        "provider": "GOOGLE",
        "model": model,
        "wording": 1,
        "cutoffs": {"yes": 0.5},
        "right": 0.9,
        "tested": 10,
        "day": "2026-12-26",
    }
    return Seat(**{**fields, **given})


def test_the_file_is_read_and_written_without_a_change():
    assert as_text(SEATS) == jobs.FILE.read_text(encoding="utf-8")


def test_every_cutoff_belongs_to_the_words_of_today():
    """New words with an old cutoff: nobody has measured that pair."""
    assert {(s.job, s.wording) for s in SEATS} == set(WORDINGS.items())


def test_every_model_on_a_job_is_a_known_decision_model():
    known = {(k.provider, k.model) for k in DECISION_MODELS}
    assert {(s.provider, s.model) for s in SEATS} <= known


def test_the_models_of_one_job_have_a_limit_for_the_same_answers():
    for job in WORDINGS:
        names = [set(s.cutoffs) for s in SEATS if s.job == job]
        assert all(one == names[0] for one in names), job


def test_a_situation_of_a_chat_question_has_a_limit():
    names = {name for s in SEATS if s.job == "situation" for name in s.cutoffs}
    assert names == set(chat_situation.SITUATIONS)


def test_a_dead_model_is_not_asked_and_the_order_stays():
    three = (seat("one"), seat("two"), seat("three"))
    dead = Known("GOOGLE", "one", DEAD, 0.1, "")
    alive = Known("GOOGLE", "two", TRUSTED, 0.1, "")
    found = seats_of("x", three, (dead, alive))
    assert [s.model for s in found] == ["two", "three"]


def test_an_unknown_job_is_a_mistake_and_a_dead_job_is_none():
    with pytest.raises(KeyError):
        seats_of("no such job")
    dead = Known("GOOGLE", "one", DEAD, 0.1, "")
    assert seats_of("x", (seat("one"),), (dead,)) == ()


@pytest.mark.parametrize("change", [{"right": 1.2}, {"cutoffs": {"yes": 7}}, {"no": 1}])
def test_a_broken_line_is_named(change):
    line = {**json.loads(as_text([seat()])), **change}
    with pytest.raises(ValueError, match="line 2"):
        read(as_text([seat()]) + json.dumps(line))


def test_a_limit_is_asked_for_the_model_that_answered():
    for one in SEATS:
        assert jobs.limits(one.job, one.decision_model) == one.cutoffs
