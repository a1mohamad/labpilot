"""Which functions of a big work are read first? The decision model is faked."""

import re

import pytest

from labpilot.agent import BEST_TOKENS, Case, TurnError
from labpilot.api import best_places as module
from labpilot.api.best_places import (
    ASKED_A_CALL,
    MOST_IN_ONE_FILE,
    MOST_PIECES,
    make_best_places,
)
from labpilot.llm import AllFreeTiersExhausted, Answer, Decided
from tests.fakes import work

SMALL = work("A", {"a.py": "RATE = 0.1\n"})


def code(first: int, functions: int) -> str:
    body = "x" * 400
    numbers = range(first, first + functions)
    return "\n".join(f"def f{n}():\n    return '{body}'" for n in numbers)


def big(functions: int, side: str = "B"):
    return work(side, {"big.py": code(0, functions)})


def three_files(functions: int):
    """The functions f0, f1, ... of one work, in a.py, b.py and c.py."""
    names = ("a.py", "b.py", "c.py")
    files = {name: code(n * functions, functions) for n, name in enumerate(names)}
    return work("B", files)


@pytest.fixture
def scored(monkeypatch):
    """A decision model that likes the files and functions that are named in `liked`.
    A call that holds the name in `liked["silent"]` gets no answer."""
    asked, liked = [], {}

    def decide_with(models, text, questions, *, total_seconds):
        asked.append((text, questions))
        if liked.get("silent", "nothing is silent") in text:
            raise AllFreeTiersExhausted(())
        names = re.findall(r"=== PIECE (\d+) ===\n\w+\.py::(f\d+)", text)
        names = names or re.findall(r"=== FILE (\d+) ===\n(\S+)", text)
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
    assert len(best["B"]) == 200 and len(asked) == -(-200 // ASKED_A_CALL)


def test_a_side_that_is_read_whole_is_not_asked_about(scored):
    best = make_best_places()(Case("why?", {"A": SMALL, "B": big(200)}))
    assert SMALL.tokens <= BEST_TOKENS and best["A"] == SMALL.whole()
    assert all("RATE" not in text for text, _ in scored[0])


def test_only_the_functions_of_the_best_files_are_asked_in_a_work_with_many(scored):
    asked, liked = scored
    liked.update({"c.py": 0.9, "a.py": 0.5, "f250": 0.8})
    best = make_best_places()(Case("why?", {"B": three_files(120)}))["B"]
    assert MOST_PIECES < 3 * 120 and best[0].name == "f250"
    assert {place.source for place in best} == {"c.py", "a.py"}
    assert all("b.py::" not in text for text, _ in asked)


def test_a_file_that_has_no_room_does_not_shut_out_the_smaller_one_behind_it(scored):
    files = {"a.py": code(0, 200), "b.py": code(200, 150), "c.py": code(350, 90)}
    scored[1].update({"a.py": 0.9, "b.py": 0.8, "c.py": 0.7})
    best = make_best_places()(Case("why?", {"B": work("B", files)}))["B"]
    assert {place.source for place in best} == {"a.py", "c.py"}


def test_a_file_is_asked_about_by_its_path_and_the_names_in_it(scored):
    make_best_places()(Case("why is it slow?", {"B": three_files(120)}))
    text, questions = scored[0][0]
    assert "why is it slow?" in text and "=== FILE 1 ===\nb.py\nf120, f121" in text
    assert set(questions) == {"0", "1", "2"} and "return" not in text


def test_functions_without_an_answer_get_the_chance_of_their_file(scored):
    """Three groups with an answer were once thrown away because a fourth had none."""
    asked, liked = scored
    # The second call is silent: f60 to f79 of a.py and f80 to f119 of b.py.
    liked.update({"silent": "b.py::f90", "a.py": 0.2, "b.py": 0.7, "f3": 0.6})
    best = make_best_places()(Case("why?", {"B": three_files(80)}))["B"]
    assert len(best) == 240
    assert names(best)[:42] == [*(f"f{n}" for n in range(80, 120)), "f3", "f60"]


def test_when_nobody_answers_the_choice_is_left_to_the_normal_model(scored):
    scored[1]["silent"] = "why?"
    with pytest.raises(TurnError):
        make_best_places()(Case("why?", {"B": big(200)}))


def test_one_file_with_too_many_functions_is_left_to_the_normal_model(scored):
    with pytest.raises(TurnError):
        make_best_places()(Case("why?", {"B": big(MOST_IN_ONE_FILE + 1)}))
    assert all("=== PIECE" not in text for text, _ in scored[0])


def test_a_call_reads_the_question_and_only_the_start_of_each_function(scored):
    make_best_places()(Case("why is it slow?", {"B": big(120)}))
    text, _ = scored[0][0]
    assert "why is it slow?" in text and "big.py::f0" in text
    assert "x" * 301 not in text
