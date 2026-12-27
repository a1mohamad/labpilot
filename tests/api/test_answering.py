"""The answer (D180) and the turns of the agent: which route, code and tools."""

from dataclasses import replace

import pytest

from labpilot.agent import (
    ACTIONS_A_TURN,
    BUG,
    BUG_CHECK,
    CHANGES,
    CHECK,
    COMPARE,
    DIFFER,
    DIFFERENCE,
    EXPLAIN,
    NOTHING,
    PROBABLE,
    PROVEN,
    RESULT,
    Case,
    Finding,
    Notes,
    Place,
    Proof,
    TurnError,
)
from labpilot.agent.action import TOOLS
from labpilot.api.answering import ANSWER_CODE_TOKENS, answer_places, answer_task
from labpilot.api.finding_lines import (
    DIFFERENT_LIST,
    LINE_CHARS,
    NOTHING_PROVEN,
    NUMBERS_LIST,
    PROBABLE_LIST,
    PROVEN_LIST,
    SMALL_LIST,
    finding_line,
    notes_text,
)
from labpilot.api.investigating import allowed_tools, make_turn_taker, open_places
from labpilot.api.start_facts import StartFacts
from tests.fakes import LAST_TURN, FakeModel, work

CODE = "\n\n".join(f"def f{n}():\n    return {n}" for n in range(6))
A, B = work("A", {"a.py": CODE}), work("B", {"b.py": CODE})
CASE = Case("why?", {"A": A, "B": B}, DIFFER)


def bug(name: str, effect: str = CHANGES) -> Finding:
    place = B.find(f"b.py::{name}")
    return Finding(BUG, name, effect, "it breaks", b=Proof(place, name), sure=PROVEN)


@pytest.mark.parametrize(
    ("sides", "wants", "task"),
    [
        ((), EXPLAIN, "respond_chat"),
        (("B",), DIFFER, "respond_one"),
        (("A", "B"), CHECK, "respond_one"),
        (("A", "B"), EXPLAIN, "respond_one"),
        (("A", "B"), DIFFER, "respond_two"),
    ],
)
def test_the_long_report_is_only_for_a_cause_between_two_works(sides, wants, task):
    assert answer_task(sides, wants) == task


def test_the_code_behind_what_matters_comes_first_then_the_newest_open_place():
    notes = Notes(open=(B.find("b.py::f0"), B.find("b.py::f1")))
    notes = notes.with_findings([bug("f2", NOTHING), bug("f3")])
    names = [place.name for place in answer_places(CASE, notes)]
    assert names == ["f3", "f2", "f1", "f0"]


def test_the_code_of_an_answer_stays_under_its_limit():
    long = {"b.py": "\n\n".join(f"def f{n}():\n    '{'x' * 9000}'" for n in range(60))}
    case = Case("why?", {"B": work("B", long)}, DIFFER)
    places = answer_places(case, Notes(open=case.works["B"].units_in("b.py")))
    used = sum(case.works["B"].cost(place) for place in places)
    assert 0 < used <= ANSWER_CODE_TOKENS and len(places) < 60


def test_a_place_of_a_side_that_the_question_left_out_is_not_read():
    notes = Notes(open=(A.find("a.py::f0"), B.find("b.py::f1")))
    only_b = Case("ok?", {"B": B})
    assert [place.side for place in answer_places(only_b, notes)] == ["B"]
    assert open_places(only_b, notes) == {"B": (B.find("b.py::f1"),)}


# ---- the notes as text


def test_the_notes_say_what_was_not_checked_and_that_nothing_was_found():
    text = notes_text(Notes(checked=True, failed=("bug check of b.py: no model",)))
    assert "(nothing was found)" in text
    assert "DID NOT WORK (so it is NOT checked)\n- bug check of b.py" in text
    assert notes_text(Notes()) == ""


def test_one_finding_is_one_short_line_with_its_proof():
    line = finding_line(bug("f3"))
    assert line.startswith("[bug; changes; proven in the code] f3. So: it breaks.")
    assert "B: `f3` (b.py · f3)" in line
    place = Place("B", "b.py", 1, 1)
    long = Finding(BUG, "w " * 900, CHANGES, "h", b=Proof(place, "q"))
    assert len(finding_line(long)) == LINE_CHARS


# ---- the lists that the answer reads (M108)


def in_which_list(notes: Notes, **how) -> dict[str, list[str]]:
    """The lines under each head, from the text itself."""
    text = notes_text(notes, lists=True, **how)
    blocks = [block.split("\n") for block in text.split("\n\n")]
    return {head: lines for head, *lines in blocks}


def test_each_finding_stands_in_the_list_that_says_how_to_tell_it():
    sure, small, maybe = (
        bug("f0"),
        bug("f1", NOTHING),
        replace(bug("f2"), sure=PROBABLE),
    )
    number = Finding(RESULT, "accuracy 0.72", "", "")
    found = in_which_list(Notes().with_findings([number, maybe, small, sure]))
    assert list(found) == [PROVEN_LIST, PROBABLE_LIST, SMALL_LIST, NUMBERS_LIST]
    lines = [line for (line,) in found.values()]
    assert ["f0" in lines[0], "f2" in lines[1], "f1" in lines[2]] == [True] * 3
    assert "accuracy" in lines[3]


def test_a_small_finding_that_is_not_proven_is_only_probable():
    unsure = replace(bug("f1", NOTHING), sure=PROBABLE)
    assert SMALL_LIST not in in_which_list(Notes().with_findings([unsure]))


def test_the_answer_reads_that_nothing_is_proven_when_all_is_only_probable():
    """Silence here became "3 real problems. The code shows it" about right code."""
    found = in_which_list(Notes().with_findings([replace(bug("f2"), sure=PROBABLE)]))
    assert found[PROVEN_LIST] == [NOTHING_PROVEN]


def test_a_finding_keeps_its_number_in_the_lists_because_a_guess_names_it():
    notes = Notes().with_findings([bug("f1", NOTHING), bug("f0")])
    found = in_which_list(notes)
    assert found[PROVEN_LIST][0].startswith("2. ")
    assert found[SMALL_LIST][0].startswith("1. ")


def test_a_difference_is_no_proven_problem_when_the_person_asks_if_it_is_right():
    """Two lines prove that A and B differ, never that B is wrong. Four options of a
    correct library were told as "4 proven problems" (2026-12-27)."""
    spots = [
        Proof(w.find(f"{f}::f0"), t) for w, f, t in ((A, "a.py", "x"), (B, "b.py", "y"))
    ]
    other = Finding(
        DIFFERENCE, "loose mode", CHANGES, "more is accepted", *spots, sure=PROVEN
    )
    small = replace(other, what="a name", effect=NOTHING, b=Proof(spots[1].place, "z"))
    notes = Notes().with_findings([other, small, bug("f1")])
    right = in_which_list(notes, is_it_right=True)
    assert "f1" in right[PROVEN_LIST][0] and len(right[PROVEN_LIST]) == 1
    assert "loose mode" in right[DIFFERENT_LIST][0] and "a name" in right[SMALL_LIST][0]
    # "Why do they differ?" is another question: there a proven difference is a cause.
    assert DIFFERENT_LIST not in in_which_list(notes)


def test_the_turns_of_the_agent_read_one_list():
    text = notes_text(Notes(checked=True).with_findings([bug("f0")]))
    assert text.startswith("FINDINGS\n1. ") and PROVEN_LIST not in text.split("\n")


# ---- a turn


def test_a_lone_work_is_not_compared_and_a_reference_alone_is_not_checked():
    assert COMPARE not in allowed_tools(Case("?", {"B": B}), TOOLS)
    assert BUG_CHECK not in allowed_tools(Case("?", {"A": A}), TOOLS)
    assert allowed_tools(CASE, TOOLS) == tuple(TOOLS)


def test_a_turn_reads_the_notes_and_the_open_code_and_only_its_own_tools():
    model = FakeModel(take_turn=LAST_TURN)
    notes = Notes(open=(B.find("b.py::f4"),), checked=True)
    take_turn = make_turn_taker(model, StartFacts(None), TOOLS)
    case = Case("is it right?", {"B": B}, DIFFER)
    turn = take_turn({"notes": notes, "turn": 1}, case)
    assert turn.done
    (prompt,) = model.prompts_of("take_turn")
    assert "return 4" in prompt and "return 5" not in prompt
    assert "is it right?" in prompt and "(nothing was found)" in prompt
    assert f"{ACTIONS_A_TURN}" in prompt and "compare" not in prompt.split("TOOLS")[-1]


def test_when_nobody_takes_the_turn_the_loop_hears_it():
    take_turn = make_turn_taker(FakeModel(), StartFacts(None), TOOLS)
    with pytest.raises(TurnError):
        take_turn({"notes": Notes(), "turn": 0}, Case("?", {"B": B}, DIFFER))
