import pytest

from labpilot.agent.clear_schema import read_clear
from labpilot.agent.decide_schema import read_need
from labpilot.agent.errors import ClearError, DecideError, TurnError
from labpilot.agent.guess import OPEN, REJECTED, SUPPORTED
from labpilot.agent.turn_schema import read_choice, read_turn
from tests.fakes import A_CODE, B_CODE, work

WORKS = {"A": work("A", {"a.py": A_CODE}), "B": work("B", {"b.py": B_CODE})}
PIECES = {side: one.whole() for side, one in WORKS.items()}


def turn(findings=2, limit=3, **given):
    base = {"guesses": [], "actions": [], "done": False}
    return read_turn(
        {**base, **given}, works=WORKS, pieces=PIECES, findings=findings, limit=limit
    )


def guess(status, findings=()):
    return {"text": "the rate", "why": "w", "status": status, "findings": findings}


def test_a_guess_is_supported_by_a_finding_and_not_by_a_feeling():
    (one, two, three) = turn(
        guesses=[guess("supported", [2]), guess("supported"), guess("supported", [7])]
    ).guesses
    assert (one.status, one.findings) == (SUPPORTED, (1,))
    assert two.status == OPEN and three.status == OPEN


def test_a_rejected_guess_needs_no_finding():
    assert turn(guesses=[guess("rejected")]).guesses[0].status == REJECTED


def test_the_actions_are_real_tools_each_once_and_not_too_many():
    read = {"tool": "read", "b": ["b.py"]}
    searches = [{"tool": "search", "text": f"{n}"} for n in range(9)]
    made = turn(
        actions=[
            read,
            read,
            {"tool": "run_code"},
            *searches,
        ],
        limit=3,
    )
    assert [action.tool for action in made.actions] == ["read", "search", "search"]


def test_what_the_agent_saw_needs_a_real_line_like_every_finding():
    seen = {"what": "w", "how": "h", "effect": "changes", "b_piece": 1}
    real, made_up = {**seen, "b_line": "RATE = 0.5"}, {**seen, "b_line": "RATE = 9"}
    assert len(turn(seen=[real, made_up]).seen) == 1


def test_only_a_clear_yes_ends_the_loop():
    assert turn(done=True).done and not turn(done="yes").done


def test_a_turn_without_its_guesses_asks_the_next_model():
    with pytest.raises(TurnError):
        read_turn({}, works=WORKS, pieces=PIECES, findings=0, limit=3)


def test_the_choice_keeps_the_names_and_the_searches_of_the_sides_that_exist():
    given = {
        "a_places": ["a.py::train"],
        "b_places": ["b.py"],
        "guesses": ["the rate"],
        "searches": [{"side": "B", "words": " RATE "}, {"side": "C", "words": "x"}],
    }
    choice = read_choice(given, works=WORKS)
    assert (choice.a, choice.b) == (("a.py::train",), ("b.py",))
    assert choice.searches == (("B", "RATE"),) and choice.guesses[0].status == OPEN


def test_a_choice_of_places_that_do_not_exist_asks_the_next_model():
    with pytest.raises(TurnError):
        read_choice({"a_places": ["x.py"], "b_places": ["y.py"]}, works=WORKS)


def test_a_clear_question_is_one_line_and_an_offer_never_repeats_it():
    made = read_clear(
        {"clear_question": "Why  is\nB worse?", "ask": "why is b worse?"}, "?"
    )
    assert (made.question, made.ask) == ("Why is B worse?", "")


def test_a_missing_or_endless_clear_question_asks_the_next_model():
    for given in ({}, {"clear_question": " "}, {"clear_question": "x" * 2_000}):
        with pytest.raises(ClearError):
            read_clear(given, "why?")


def test_a_need_is_read_with_the_sides_that_are_there():
    given = {"files": True, "about": "B", "wants": "bugs", "everything": True}
    found = read_need(given, ("A", "B"))
    assert (found.sides, found.wants, found.everything) == (("B",), "bugs", True)
    with pytest.raises(DecideError):
        read_need({**given, "wants": "gossip"}, ("A", "B"))


def test_a_search_whose_side_is_no_text_is_left_out():
    works = {"A": work("A", {"a.py": "x = 1"})}
    given = {"a_places": ["a.py"], "searches": [{"side": ["A"], "words": "x"}]}
    assert read_choice(given, works=works).searches == ()
