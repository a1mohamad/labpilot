"""Which functions of a big work are read first? The decision model is faked."""

import re

import pytest

from labpilot.agent import SIDE_TOKENS, Case, TurnError
from labpilot.api import best_places as module
from labpilot.api.best_places import MOST_PIECES, PIECES_A_CALL, make_best_places
from labpilot.llm import AllFreeTiersExhausted, Answer, Decided
from tests.fakes import work

SMALL = work("A", {"a.py": "RATE = 0.1\n"})


def big(functions: int, side: str = "B"):
    body = "x" * 400
    code = "\n".join(f"def f{n}():\n    return '{body}'" for n in range(functions))
    return work(side, {"big.py": code})


@pytest.fixture
def scored(monkeypatch):
    """A decision model that likes the functions whose number is in `liked`."""
    asked, liked = [], {}

    def decide_with(models, text, questions, *, total_seconds):
        asked.append((text, questions))
        if "silent" in liked:
            raise AllFreeTiersExhausted(())
        names = re.findall(r"=== PIECE (\d+) ===\nbig.py::(f\d+)", text)
        assert {n for n, _ in names} == set(questions)
        chance = {n: Answer("noul", liked.get(name, 0.1)) for n, name in names}
        return Decided(models[0], chance)

    monkeypatch.setattr(module, "decide_with", decide_with)
    return asked, liked


def names(places):
    return [place.name for place in places]


def test_the_places_come_with_the_best_chance_first_over_all_calls(scored):
    asked, liked = scored
    liked.update(f3=0.6, f150=0.9)
    best = make_best_places()(Case("why?", {"B": big(200)}))
    assert names(best["B"])[:4] == ["f150", "f3", "f0", "f1"]
    assert len(best["B"]) == 200 and len(asked) == -(-200 // PIECES_A_CALL)


def test_a_side_that_is_read_whole_is_not_asked_about(scored):
    best = make_best_places()(Case("why?", {"A": SMALL, "B": big(200)}))
    assert SMALL.tokens <= SIDE_TOKENS and best["A"] == SMALL.whole()
    assert all("RATE" not in text for text, _ in scored[0])


def test_one_call_that_fails_leaves_the_choice_to_the_normal_model(scored):
    """Half of the chances would hide the other half of the code."""
    scored[1]["silent"] = 1
    with pytest.raises(TurnError):
        make_best_places()(Case("why?", {"B": big(200)}))


def test_a_huge_work_is_not_sent_to_the_decision_model(scored):
    with pytest.raises(TurnError):
        make_best_places()(Case("why?", {"B": big(MOST_PIECES + 1)}))
    assert scored[0] == []


def test_a_call_reads_the_question_and_only_the_start_of_each_function(scored):
    make_best_places()(Case("why is it slow?", {"B": big(120)}))
    text, _ = scored[0][0]
    assert "why is it slow?" in text and "big.py::f0" in text
    assert "x" * 301 not in text
