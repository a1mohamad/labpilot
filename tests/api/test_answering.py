"""The answer (D180): which route, which code, and how the notebook is told."""

from dataclasses import replace

import pytest

from labpilot.agent import (
    BUG,
    CHANGES,
    CHECK,
    DIFFER,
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
)
from labpilot.api.answering import ANSWER_CODE_TOKENS, answer_places, answer_task
from labpilot.api.finding_lines import (
    LINE_CHARS,
    NOTHING_PROVEN,
    NUMBERS_LIST,
    PROBABLE_LIST,
    PROVEN_LIST,
    SMALL_LIST,
    finding_line,
    notes_text,
)
from tests.fakes import work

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


def in_which_list(notes: Notes) -> dict[str, list[str]]:
    """The lines under each head, from the text itself."""
    blocks = [
        block.split("\n") for block in notes_text(notes, lists=True).split("\n\n")
    ]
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
