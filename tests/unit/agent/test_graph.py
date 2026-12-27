"""The whole graph with fakes: which steps run, in every situation (D170, D171)."""

from dataclasses import replace

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from labpilot.agent import (
    Correspondence,
    Finding,
    Need,
    Notes,
    Place,
    Proof,
    build_graph,
)
from labpilot.agent.action import BUG_CHECK, READ, TEXT_SEARCH, Action
from labpilot.agent.choose import SIDE_TOKENS
from labpilot.agent.clear_schema import ClearQuestion
from labpilot.agent.errors import (
    ClearError,
    DecideError,
    GateError,
    TurnError,
)
from labpilot.agent.finding import CHANGES, DIFFERENCE, NOTHING, PROVEN, RESULT
from labpilot.agent.first_round import READ_WHOLE_TOKENS, WHOLE_TOKENS
from labpilot.agent.graph import MAX_STEPS
from labpilot.agent.guess import SUPPORTED, Guess
from labpilot.agent.need import BUGS, CHECK, DIFFER, EXPLAIN, RESULTS
from labpilot.agent.start import Copied
from labpilot.agent.stop_rules import (
    ACTIONS_SECONDS,
    DONE,
    MAX_TURNS,
    MODEL_FAILED,
    SETTLED,
    TIME_LIMIT,
    TURN_LIMIT,
    TURN_SECONDS,
)
from labpilot.agent.tools import Look
from labpilot.agent.turn_schema import Turn
from labpilot.clock import (
    ANSWER_SECONDS,
    EVERYTHING_SECONDS,
    QUESTION_SECONDS,
    question_clock,
    seconds_left,
)
from labpilot.ingest import Chunk
from tests.fakes import FakeTool, Graph, work

A_PLACE, B_PLACE = Place("A", "a.py", 1, 1), Place("B", "b.py", 1, 1)
RATE = Finding(
    DIFFERENCE,
    "the rate differs",
    CHANGES,
    "it learns faster",
    a=Proof(A_PLACE, "RATE = 0.1"),
    b=Proof(B_PLACE, "RATE = 0.5"),
    sure=PROVEN,
)
# About 45,000 estimated tokens: far over what is read whole.
BIG = {
    "big.py": "\n".join(f"def f{n}():\n    return '{'x' * 90}'" for n in range(1400))
}


BIG_WORK = work("B", BIG)


def run(graph, question="why?", a="A-1", b="B-1", **given):
    built = build_graph(graph.parts())
    return built.invoke({"question": question, "a": a, "b": b, **given})


def steps(graph):
    return [c for c in graph.calls if not str(c).startswith(("summarize", "claims"))]


def look_again(text):
    action = Action(TEXT_SEARCH, text=text)
    return Turn(guesses=(), seen=(), actions=(action,), done=False)


# ---- the situations


def test_a_small_pair_is_compared_whole_and_needs_no_turn():
    graph = Graph()
    graph.compare = FakeTool("compare", Look("compared", findings=(RATE,)))
    final = run(graph)
    assert steps(graph) == ["clear", "decide", "gate", "copies", "answer"]
    (action,) = graph.compare.actions
    assert {place.source for place in action.places} == {"a.py", "b.py"}
    assert final["result"] == "answer to why?"
    assert final["notes"].findings == (RATE,)


def test_a_chat_without_files_goes_straight_to_the_answer():
    graph = Graph()
    run(graph, a="", b="")
    assert steps(graph) == ["answer"]


def test_a_question_that_needs_no_file_is_answered_at_once():
    graph = Graph()
    graph.need = Need(files=False, sides=())
    run(graph)
    assert steps(graph) == ["clear", "decide", "answer"]


def test_a_follow_up_that_the_notes_answer_looks_at_nothing_new():
    graph = Graph()
    graph.need = Need(True, ("A", "B"), DIFFER, saved=True)
    final = run(graph, notes_of="A-1+B-1")
    assert steps(graph) == ["clear", "decide", "answer"] and not graph.compare.actions
    assert final["notes_of"] == "A-1+B-1"


@pytest.mark.parametrize("before", ["A-1+B-0", "+B-1", "", None])
def test_the_notes_about_another_file_never_answer_a_question(before):
    # "Is it fixed now?" after a new upload of B: the old notes name the old bug.
    graph = Graph()
    graph.need = Need(True, ("A", "B"), DIFFER, saved=True)
    given = {} if before is None else {"notes_of": before}
    final = run(graph, **given)
    assert len(graph.compare.actions) == 1 and final["need"].saved is False


def test_a_question_about_one_side_skips_the_gate_and_never_compares():
    graph = Graph()
    graph.need = Need(True, ("B",), BUGS)
    run(graph)
    assert "gate" not in graph.calls and not graph.compare.actions
    assert len(graph.bug_check.actions) == 1


def test_a_reference_alone_is_read_and_never_checked_for_bugs():
    graph = Graph()
    graph.need = Need(True, ("A",), BUGS)
    final = run(graph, b="")
    assert final["need"].wants == EXPLAIN
    assert not graph.bug_check.actions and not graph.compare.actions


def test_is_it_correct_on_two_works_compares_and_checks_for_bugs():
    graph = Graph()
    graph.need = Need(True, ("A", "B"), BUGS)
    run(graph)
    assert len(graph.compare.actions) == len(graph.bug_check.actions) == 1


def test_a_fact_in_a_small_work_is_read_whole_and_needs_no_turn():
    graph = Graph()
    graph.need = Need(True, ("A", "B"), CHECK)
    final = run(graph)
    assert steps(graph) == ["clear", "decide", "gate", "copies", "answer"]
    assert final["read_all"] is True


def test_a_big_pair_first_chooses_places_and_searches_inside_them():
    graph = Graph(b=work("B", BIG))
    graph.choice = graph.choice.__class__(("a.py",), ("big.py::f3",), (), ())
    run(graph)
    assert steps(graph)[3:] == [
        "copies",
        "best",
        "choose",
        "search",
        "search",
        "turn",
        "answer",
    ]
    (action,) = graph.compare.actions
    assert {place.name for place in action.on("B")} == {"f3"}


@pytest.mark.parametrize(("wants", "whole"), [(CHECK, True), (DIFFER, False)])
def test_a_fact_in_a_middle_work_is_read_whole_and_a_comparison_is_not(wants, whole):
    """No check reads the code for a fact, so the answer reads all of it itself."""
    middle = {
        "b.py": "\n".join(f"def f{n}():\n    return '{'x' * 90}'" for n in range(950))
    }
    graph = Graph(b=work("B", middle))
    assert WHOLE_TOKENS < graph.works["B"].tokens < READ_WHOLE_TOKENS
    graph.need = Need(True, ("A", "B"), wants)
    assert run(graph)["read_all"] is whole
    assert ("best" in graph.calls) is not whole and ("turn" in graph.calls) is not whole


def big_pair(*names: str) -> Graph:
    """B is too big to be read whole, and its best places are these, best first."""
    b = work("B", BIG)
    graph = Graph(b=b)
    graph.best = {"A": graph.works["A"].whole(), "B": b.find_all(names)}
    return graph


def test_the_best_places_of_a_big_pair_need_no_normal_model_and_no_search():
    graph = big_pair("big.py::f3", "big.py::f1")
    run(graph)
    assert "choose" not in graph.calls and "search" not in graph.calls
    (action,) = graph.compare.actions
    # The best one first: a strong model reads only the first places.
    assert [place.name for place in action.on("B")] == ["f3", "f1"]


def test_the_best_place_is_the_newest_one_so_the_next_steps_read_it_first():
    graph = big_pair("big.py::f3", "big.py::f1")
    run(graph)
    opened = graph.states[0]["notes"].open
    assert [place.name for place in opened if place.side == "B"] == ["f1", "f3"]


def test_only_the_best_places_that_fit_a_side_are_opened():
    names = [place.name for place in BIG_WORK.units_in("big.py")]
    graph = big_pair(*(f"big.py::{name}" for name in names))
    run(graph)
    chosen = graph.compare.actions[0].on("B")
    used = sum(BIG_WORK.cost(place) for place in chosen)
    assert SIDE_TOKENS - 2_000 < used <= SIDE_TOKENS < BIG_WORK.tokens
    assert "f0" in {place.name for place in chosen}


def test_what_the_person_named_is_opened_before_the_best_places():
    b = work("B", {**BIG, "ppo.py": "RATE = 0.5"})
    graph = Graph(b=b)
    graph.best = {"A": graph.works["A"].whole(), "B": b.units_in("big.py")}
    run(graph, question="why is my PPO worse?")
    assert "ppo.py" in {place.source for place in graph.compare.actions[0].on("B")}


def test_a_big_file_that_was_chosen_only_says_where_to_search():
    # As a place it would swallow the pieces that the search found in it, and then be
    # too big to show: a comparison of two notebooks read nothing (2026-12-25).
    b = work("B", BIG)
    at = b.find("big.py::f3")
    graph = Graph(b=b)
    graph.choice = graph.choice.__class__(("a.py",), ("big.py",), (), ())
    graph.found = (Chunk("def f3():", "big.py", at.start, at.start, "B", "B-1", 7),)
    run(graph)
    (action,) = graph.compare.actions
    assert [place.name for place in action.on("B")] == ["f3"]
    assert [place.source for place in action.on("A")] == ["a.py"]


def test_the_first_round_still_runs_when_the_search_finds_nothing():
    graph = Graph(b=work("B", BIG))
    graph.choice = graph.choice.__class__(("a.py",), ("big.py",), (), ())
    run(graph)
    assert [place.source for place in graph.compare.actions[0].on("B")] == ["big.py"]


NUMBER = Finding(RESULT, "accuracy 0.9", NOTHING, b=Proof(B_PLACE, "acc 0.9"))


@pytest.mark.parametrize(
    ("numbers", "compared"), [((), 1), ((NUMBER,), 0)], ids=["none", "some"]
)
def test_a_question_about_results_without_a_number_is_answered_from_the_code(
    numbers, compared
):
    """Numbers say what happened. With none reported, one of six saved runs ended with
    nothing at all, because the comparison was left to a weak model (M142)."""
    graph = Graph()
    graph.need = Need(True, ("A", "B"), RESULTS)
    graph.analyze = FakeTool("analyze_results", Look("numbers", findings=numbers))
    graph.compare = FakeTool("compare", Look("compared", findings=(RATE,)))
    final = run(graph)
    assert len(graph.analyze.actions) == 1
    assert len(graph.compare.actions) == compared
    assert len(final["notes"].findings) == 1


def test_a_question_about_the_results_of_one_work_starts_no_other_check():
    graph = Graph()
    graph.need = Need(True, ("B",), RESULTS)
    graph.analyze = FakeTool("analyze_results", Look("no numbers"))
    run(graph, a="")
    assert not graph.compare.actions and not graph.bug_check.actions


def test_everything_asked_for_goes_over_all_files_without_the_agent():
    graph = Graph(b=work("B", {**BIG, "small.py": "x = 1"}))
    graph.need = Need(True, ("B",), BUGS, everything=True)
    run(graph)
    assert "turn" not in graph.calls and "choose" not in graph.calls
    assert len(graph.bug_check.actions) > 1


def test_identical_files_end_the_comparison_by_code_alone():
    graph = Graph()
    graph.copied = Copied("all files are identical", same=True)
    final = run(graph)
    assert not graph.compare.actions and "turn" not in graph.calls
    assert "all files are identical" in final["notes"].looked


def test_identical_files_are_still_checked_when_the_question_is_about_bugs():
    graph = Graph()
    graph.copied = Copied("all files are identical", same=True)
    graph.need = Need(True, ("B",), BUGS)
    run(graph)
    assert len(graph.bug_check.actions) == 1


def test_a_changed_copy_compares_only_the_changed_places():
    graph = Graph(b=work("B", {**BIG, "b.py": "x = 1"}))
    graph.copied = Copied("one changed copy", places=(A_PLACE, B_PLACE))
    run(graph)
    assert "choose" not in graph.calls
    assert graph.compare.actions[0].places == (A_PLACE, B_PLACE)
    # Every changed line was compared, so nothing is open, also when nothing matters.
    assert "turn" not in graph.calls


def test_fast_gives_the_answer_after_the_first_round():
    graph = Graph()
    run(graph, fast=True)
    assert len(graph.compare.actions) == 1 and "turn" not in graph.calls


# ---- the gate


def test_two_works_that_do_not_belong_together_stop_with_a_prepared_answer():
    graph = Graph()
    graph.verdict = Correspondence("NONE", "one is about birds")
    final = run(graph)
    assert final["result"] == "halt: one is about birds"
    assert "answer" not in graph.calls and not graph.compare.actions


def test_a_gate_that_cannot_judge_lets_the_run_go_on():
    graph = Graph()
    graph.verdict = GateError("no tier")
    assert run(graph)["result"] == "answer to why?"


# ---- the loop


def unsettled():
    """A big pair in which the first check found nothing: then the agent looks on."""
    return Graph(b=work("B", BIG))


def test_a_check_that_did_not_work_is_followed_by_a_turn():
    graph = Graph()
    graph.compare = FakeTool("compare", Look("compare: no model answered", failed=True))
    run(graph)
    assert graph.calls.count("turn") == 1


@pytest.mark.parametrize(("effect", "turns"), [(CHANGES, 0), (NOTHING, 1)])
def test_in_a_big_pair_only_a_finding_that_matters_ends_the_search(effect, turns):
    graph = unsettled()
    found = replace(RATE, effect=effect)
    graph.compare = FakeTool("compare", Look("compared", findings=(found,)))
    final = run(graph)
    assert graph.calls.count("turn") == turns
    assert (final["notes"].stopped == SETTLED) == (turns == 0)


def test_a_small_pair_in_which_nothing_differs_needs_no_turn():
    """All of it was read: "the two do the same thing" is a full answer (D199)."""
    graph = Graph()
    assert run(graph)["notes"].stopped == SETTLED and "turn" not in graph.calls


def test_a_finding_of_an_earlier_question_does_not_end_the_search():
    graph = unsettled()
    graph.known = replace(Notes().with_findings([RATE]), earlier=1)
    run(graph)
    assert graph.calls.count("turn") == 1


def test_an_action_that_the_agent_chose_runs_and_the_next_turn_sees_its_result():
    graph = unsettled()
    graph.turns = [look_again("RATE"), graph.turns[0]]
    final = run(graph)
    assert graph.calls.count("turn") == 2
    assert any('"RATE"' in line for line in final["notes"].looked)
    assert any('"RATE"' in line for line in graph.states[1]["notes"].looked)


def test_a_place_that_the_agent_opened_is_marked_as_asked_for_and_then_forgotten():
    graph = unsettled()
    graph.turns = [Turn((), (), (Action(READ, b=("f1300",)),), False), graph.turns[0]]
    final = run(graph)
    opened = BIG_WORK.find("big.py::f1300")
    turns = [state["notes"].asked for state in graph.states[:2]]
    assert turns == [(), (opened,)]
    assert final["notes"].asked == ()  # the next question starts without it


def test_an_action_that_finds_nothing_is_noted_as_nothing_and_not_as_an_error():
    graph = unsettled()
    graph.turns = [look_again("no_such_name"), graph.turns[0]]
    notes = run(graph)["notes"]
    assert any("nowhere in A (all of it was searched)" in line for line in notes.looked)
    assert notes.failed == ()


def test_the_same_action_never_runs_twice():
    graph = unsettled()
    graph.turns = [look_again("RATE")]
    final = run(graph)
    assert graph.calls.count("turn") == 2
    assert sum('"RATE"' in line for line in final["notes"].looked) == 1


@pytest.mark.parametrize(("failures", "runs"), [(0, 1), (1, 2), (9, 2)])
def test_a_check_that_did_not_work_may_start_once_more(failures, runs):
    graph = unsettled()
    silent = Look("bug check: no model answered", failed=True)
    graph.bug_check = FakeTool("bug_check", *[silent] * failures, Look("checked"))
    check = Action(BUG_CHECK, b=("big.py::f3",))
    graph.turns = [Turn((), (), (check,), False)] * 4 + [graph.turns[0]]
    run(graph)
    assert len(graph.bug_check.actions) == runs


def test_a_loop_that_never_says_done_ends_at_the_turn_limit():
    graph = unsettled()
    graph.turns = [look_again(f"word{n}") for n in range(40)]
    final = run(graph)
    assert graph.calls.count("turn") == MAX_TURNS
    assert final["notes"].stopped == TURN_LIMIT and final["result"]


def test_the_longest_run_fits_under_the_hard_limit_of_steps():
    # LangGraph would raise GraphRecursionError at MAX_STEPS.
    assert 2 * MAX_TURNS + 12 < MAX_STEPS < 60


def test_a_model_that_fails_in_the_middle_ends_the_loop_and_not_the_answer():
    graph = unsettled()
    graph.compare = FakeTool("compare", Look("compared", findings=(RATE,), failed=True))
    graph.turns = [TurnError("no tier")]
    final = run(graph)
    assert final["notes"].stopped == MODEL_FAILED
    assert final["notes"].findings == (RATE,) and final["result"] == "answer to why?"


def with_time_for_checks(seconds: float):
    return question_clock(ANSWER_SECONDS + seconds)


def test_a_turn_whose_result_could_not_be_used_is_not_begun():
    """Three of 22 questions paid for a turn and then threw its actions away (M101)."""
    graph = unsettled()
    graph.compare = FakeTool("compare", Look("compared", findings=(RATE,), failed=True))
    graph.turns = [look_again("RATE")]
    with with_time_for_checks(TURN_SECONDS - 1):
        final = run(graph)
    assert "turn" not in steps(graph) and steps(graph)[-1] == "answer"
    assert final["notes"].stopped == TIME_LIMIT
    assert final["notes"].findings == (RATE,)


def test_actions_that_could_not_end_in_time_are_not_started():
    graph = unsettled()
    graph.turns = [look_again("RATE")]
    with with_time_for_checks((TURN_SECONDS + ACTIONS_SECONDS) / 2):
        final = run(graph)
    assert steps(graph).count("turn") == 1
    assert final["notes"].stopped == TIME_LIMIT
    assert not any("text_search" in key for key in final["notes"].done)


def test_an_agent_that_is_done_is_not_told_as_out_of_time():
    graph = unsettled()
    with with_time_for_checks((TURN_SECONDS + ACTIONS_SECONDS) / 2):
        assert run(graph)["notes"].stopped == DONE


def test_everything_asked_for_gets_a_longer_clock():
    graph, left = Graph(), []
    graph.need = Need(True, ("B",), BUGS, everything=True)
    answer = graph._answer
    graph._answer = lambda state: left.append(seconds_left()) or answer(state)
    with question_clock():
        run(graph, a="")
    assert QUESTION_SECONDS < left[0] <= EVERYTHING_SECONDS


# ---- the honest cases (D199): "nothing found" is a full result everywhere


def test_nothing_found_by_the_first_check_is_an_answer_and_no_retry():
    graph = Graph()
    final = run(graph)
    assert len(graph.compare.actions) == 1
    assert final["notes"].findings == () and final["notes"].checked
    assert final["result"] == "answer to why?"


def test_a_check_that_failed_is_not_told_as_nothing_found():
    graph = Graph()
    graph.compare = FakeTool("compare", Look("compare: no model answered", failed=True))
    notes = run(graph)["notes"]
    assert notes.failed == ("compare: no model answered",)


def test_a_clean_work_ends_without_a_guess_and_without_a_finding():
    graph = Graph()
    graph.need = Need(True, ("B",), BUGS)
    final = run(graph)
    assert final["notes"].guesses == () and final["notes"].findings == ()


# ---- the steps that may fail


def test_a_rewrite_that_fails_leaves_the_persons_words():
    graph = Graph()
    graph.clear = ClearError("no tier")
    assert run(graph)["question"] == "why?"


def test_a_decision_that_fails_reads_everything_there_is():
    graph = Graph()
    graph.need = DecideError("no tier")
    found = run(graph)["need"]
    assert found == Need(True, ("A", "B"), DIFFER)


def test_a_choice_that_fails_is_replaced_by_the_search():
    graph = Graph(b=work("B", BIG))
    graph.choice = TurnError("no tier")
    graph.found = (graph.works["B"].chunks[0],)
    assert run(graph)["result"] == "answer to why?"


def test_an_error_of_our_own_reaches_the_caller():
    graph = unsettled()
    graph.turns = [KeyError("a bug")]
    with pytest.raises(KeyError):
        run(graph)


# ---- the chat


def chat(graph, saver=None):
    built = build_graph(graph.parts(), checkpointer=saver or InMemorySaver())
    config = {"configurable": {"thread_id": "c"}}

    def say(given):
        if isinstance(given, str):
            given = {"question": given, "a": "A-1", "b": "B-1"}
        return built.invoke(given, config)

    return say


def test_a_chat_remembers_the_clear_questions_the_answer_and_the_notes():
    graph = Graph()
    graph.compare = FakeTool("compare", Look("compared", findings=(RATE,)))
    say = chat(graph)
    say("first")
    second = say("second")
    assert second["history"] == ["first", "second"]
    assert second["last_answer"] == "answer to second"


def test_the_saved_chat_holds_no_code_and_no_prompt():
    graph = Graph()
    graph.turns = [Turn((), (), (Action(READ, b=("b.py",)),), False), graph.turns[0]]
    final = chat(graph)("first")
    assert "RATE = 0.5" not in str({k: v for k, v in final.items() if k != "result"})
    assert final["notes"].open == () and not {"prompt", "chunks"} & set(final)


def test_a_new_question_starts_with_new_notes():
    graph = Graph()
    graph.compare = FakeTool("compare", Look("one", findings=(RATE,)), Look("two"))
    say = chat(graph)
    say("first")
    assert say("second")["notes"].findings == ()


def test_the_places_for_the_answer_belong_to_one_question():
    """The next question may be about another part, and nobody may have scored it."""
    graph = big_pair("big.py::f3")
    say = chat(graph)
    assert "f3" in {place.name for place in say("first")["wider"]}
    graph.best = TurnError("no decision model")
    assert say("second")["wider"] == ()


def test_an_old_verdict_never_decides_a_later_question():
    graph = Graph()
    graph.verdict = Correspondence("NONE", "birds")
    say = chat(graph)
    assert say("first")["result"].startswith("halt")
    graph.need = Need(True, ("B",), BUGS)
    assert say("second")["result"] == "answer to second"


def test_a_file_left_out_of_a_message_leaves_no_summary_behind():
    say = chat(Graph())
    say("first")
    final = say({"question": "chat", "a": "", "b": ""})
    assert final["summary_a"] == "" == final["summary_b"]


def test_an_offer_to_ask_pauses_the_chat_and_the_reply_reaches_the_agent():
    graph = Graph()
    graph.clear = ClearQuestion("why?", ask="Which F1 did you get?")
    say = chat(graph)
    paused = say("why?")
    assert paused["__interrupt__"][0].value == {"question": "Which F1 did you get?"}
    assert "decide" not in graph.calls
    final = say(Command(resume="  0.82  "))
    assert final["user_reply"] == "0.82" and final["result"]
    assert graph.calls.count("clear") == 1


def test_a_skip_goes_on_without_a_reply():
    graph = Graph()
    graph.clear = ClearQuestion("why?", ask="Which F1?")
    say = chat(graph)
    say("why?")
    assert say(Command(resume=""))["user_reply"] == ""


def test_without_a_saved_chat_nobody_is_asked():
    graph = Graph()
    graph.clear = ClearQuestion("why?", ask="Which F1?")
    assert run(graph)["result"] == "answer to why?"


# ---- the shape of the graph


def test_a_supported_guess_reaches_the_answer():
    graph = unsettled()
    graph.compare = FakeTool("compare", Look("half", findings=(RATE,), failed=True))
    guess = Guess("the rate", SUPPORTED, "it is five times bigger", (0,))
    graph.turns = [Turn((guess,), (), (), True)]
    assert run(graph)["notes"].supported == (guess,)


def test_every_node_of_the_graph_runs_in_some_situation(caplog):
    import logging

    caplog.set_level(logging.INFO, logger="labpilot.timing")
    test_a_big_pair_first_chooses_places_and_searches_inside_them()
    test_everything_asked_for_goes_over_all_files_without_the_agent()
    test_two_works_that_do_not_belong_together_stop_with_a_prepared_answer()
    test_an_action_that_the_agent_chose_runs_and_the_next_turn_sees_its_result()
    test_a_skip_goes_on_without_a_reply()
    timings = [r.timing for r in caplog.records if r.name == "labpilot.timing"]
    ran = {timing["name"] for timing in timings if timing["kind"] == "step"}
    nodes = set(build_graph(Graph().parts()).get_graph().nodes)
    assert nodes - {"__start__", "__end__"} == ran


def test_a_work_with_holes_is_told_to_the_answer_as_not_checked():
    from labpilot.agent import Work

    chunks = [Chunk("x = 1", "b.py", 40, 40, "B", "B-1", 100)]
    notes = run(Graph(b=Work("B", "B-1", chunks)))["notes"]
    assert "about 39 of its lines are missing" in notes.failed[0]


def test_the_full_check_never_starts_all_its_calls_at_one_moment():
    import threading

    from labpilot.agent.run_actions import ACTIONS_AT_ONCE

    running, most, lock = [], [], threading.Lock()

    class Slow:
        name = "bug_check"

        def run(self, action, case):
            with lock:
                running.append(1)
                most.append(len(running))
            threading.Event().wait(0.01)
            with lock:
                running.pop()
            return Look("bug_check: nothing was found")

    files = {f"m{n}.py": f"x = '{'y ' * 9000}'" for n in range(12)}
    graph = Graph(b=work("B", files))
    graph.need = Need(True, ("B",), BUGS, everything=True)
    graph.bug_check = Slow()
    run(graph, a="")
    assert 1 < max(most) <= ACTIONS_AT_ONCE


def test_the_files_beside_the_work_are_checked_last():
    files = {"tests/test_net.py": "x = 1", "docs/conf.py": "y = 1", "net.py": "z = 1"}
    graph = Graph(b=work("B", files))
    graph.need = Need(True, ("B",), BUGS, everything=True)
    run(graph, a="")
    (action,) = graph.bug_check.actions
    assert [place.source for place in action.places][0] == "net.py"


def test_the_file_that_the_person_names_is_opened_also_when_the_model_forgets_it():
    files = {**BIG, "ppo.py": "RATE = 0.5"}
    graph = Graph(b=work("B", files))
    graph.choice = graph.choice.__class__(("a.py",), ("big.py::f3",), (), ())
    run(graph, "Why is my PPO worse?")
    (action,) = graph.compare.actions
    assert "ppo.py" in [place.source for place in action.on("B")]


def test_the_answer_after_a_full_check_reads_the_code_that_was_checked():
    # "Find ALL bugs" with no finding: the answer said that no code was supplied.
    graph = Graph(b=work("B", {"b.py": "x = 1", "c.py": "y = 2"}))
    graph.need = Need(True, ("B",), BUGS, everything=True)
    run(graph, a="")
    opened = graph.states[-1]["notes"].open
    assert {place.source for place in opened} == {"b.py", "c.py"}


def test_a_chat_question_beside_a_new_file_does_not_give_it_the_old_notes():
    graph = Graph()
    graph.compare = FakeTool("compare", Look("compared", findings=(RATE,)))
    say = chat(graph)
    say("why?")
    graph.need = Need(files=False, sides=())
    say({"question": "thanks", "a": "A-1", "b": "B-2"})
    # The notes are still about B-1, so they may not answer a question about B-2.
    graph.need = Need(True, ("A", "B"), DIFFER, saved=True)
    say({"question": "is it fixed now?", "a": "A-1", "b": "B-2"})
    assert len(graph.compare.actions) == 2


def test_the_same_files_after_a_chat_question_still_have_their_notes():
    graph = Graph()
    say = chat(graph)
    say("why?")
    graph.need = Need(files=False, sides=())
    say("thanks")
    graph.need = Need(True, ("A", "B"), DIFFER, saved=True)
    say("say it shorter")
    assert len(graph.compare.actions) == 1
