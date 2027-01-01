"""D177: what the checks of the agent found, saved for every chat with the files."""

import logging

import psycopg
import pytest

from labpilot.agent import (
    BUG,
    BUG_CHECK,
    CHANGES,
    COMPARE,
    NOTHING,
    PROVEN,
    Action,
    Case,
    Finding,
    Look,
    Need,
    Place,
    Proof,
    Work,
)
from labpilot.api import saved as saved_module
from labpilot.api import saved_looks
from labpilot.api.saved import SavedResults
from labpilot.api.saved_looks import KNOWN_FINDINGS, SavedTool, known_findings
from labpilot.ingest import Chunk
from labpilot.prompts import JUDGE_BUGS_VERSION, MATCH_VERSION
from tests.fakes import FakeTool, work

WORKS = {"A": work("A", {"a.py": "x = 1"}), "B": work("B", {"b.py": "x = 2\ny = 3"})}
CASE = Case("why?", WORKS)
WHOLE = Action(COMPARE, places=(*WORKS["A"].whole(), *WORKS["B"].whole()))


def finding(what="the step", effect=CHANGES):
    proof = Proof(Place("B", "b.py", 1, 2), f"x = 2 {what}")
    return Finding(BUG, what, effect, "it breaks", b=proof, sure=PROVEN)


class Store:
    """The three store functions over a dict, with an optional failure."""

    def __init__(self, monkeypatch):
        self.rows, self.broken = {}, False

        def guard():
            if self.broken:
                raise psycopg.OperationalError("gone")

        def read(conn, key):
            guard()
            return self.rows.get(key, (None, None))[0]

        def read_like(conn, prefix):
            guard()
            return [
                row for key, (row, _) in self.rows.items() if key.startswith(prefix)
            ]

        def write(conn, key, kind, payload, *, artifacts):
            guard()
            self.rows[key] = ((kind, payload), artifacts)

        monkeypatch.setattr(saved_module, "read_saved", read)
        monkeypatch.setattr(saved_module, "read_saved_like", read_like)
        monkeypatch.setattr(saved_module, "write_saved", write)


@pytest.fixture
def store(monkeypatch):
    return Store(monkeypatch)


def run(tool, saved=None, action=WHOLE, case=CASE):
    saved = saved or SavedResults("conn")
    return SavedTool(tool, saved).run(action, case), saved


def test_the_same_check_of_the_same_code_runs_once(store):
    tool = FakeTool(COMPARE, Look("one", findings=(finding(),)))
    first, made = run(tool)
    again, reused = run(tool)
    assert len(tool.actions) == 1 and first == again
    assert made.made == [COMPARE] and reused.reused == [COMPARE]
    assert [artifacts for _, artifacts in store.rows.values()] == [("A-1", "B-1")]


def test_nothing_found_is_saved_like_every_result(store):
    tool = FakeTool(COMPARE, Look("nothing was found"))
    run(tool)
    run(tool)
    assert len(tool.actions) == 1


def test_a_check_with_a_failed_call_is_never_saved(store):
    # S12-18: a half result must not answer every later question.
    tool = FakeTool(COMPARE, Look("half", failed=True), Look("whole"))
    assert run(tool)[0].failed and store.rows == {}
    assert run(tool)[0].line == "whole" and len(store.rows) == 1


@pytest.mark.parametrize(
    "other",
    [
        {"case": Case("another question", WORKS)},
        {"action": Action(COMPARE, a=("a.py",), b=("b.py::y",))},
    ],
    ids=["another question", "another place"],
)
def test_another_question_or_place_is_another_result(store, other):
    if "action" in other:
        place = Place("B", "b.py", 2, 2, "y")
        other = {"action": Action(COMPARE, places=(*WORKS["A"].whole(), place))}
    tool = FakeTool(COMPARE)
    run(tool)
    run(tool, **other)
    assert len(tool.actions) == 2


def test_a_new_wording_makes_a_new_result_and_the_old_findings_are_not_known(
    store, monkeypatch
):
    # The old judge found a "bug" that does not exist. It must not come back.
    tool = FakeTool(COMPARE, Look("one", findings=(finding(),)), Look("nothing"))
    run(tool)
    assert known().findings
    monkeypatch.setitem(saved_looks.VERSIONS, COMPARE, "99")
    assert known().findings == ()
    assert run(tool)[0].line == "nothing" and len(tool.actions) == 2


def test_a_look_of_the_quick_readers_does_not_answer_for_the_strong_ones(store):
    """Normal first, then Quick: Quick must read with its strong reader."""
    tool, saved = FakeTool(COMPARE), SavedResults("conn")
    SavedTool(tool, saved, "quick readers").run(WHOLE, CASE)
    SavedTool(tool, saved).run(WHOLE, CASE)
    SavedTool(tool, saved, "quick readers").run(WHOLE, CASE)
    assert len(tool.actions) == 2


def test_the_version_of_the_judge_is_a_part_of_the_wording_of_the_bug_check():
    assert str(JUDGE_BUGS_VERSION) in saved_looks.VERSIONS[BUG_CHECK].split(".")[1]


def test_a_check_of_a_rebuilt_work_is_not_saved(store):
    # Its text may have lost lines, and a new upload keeps the id of the work.
    chunks = [Chunk("x = 2", "b.py", 1, 1, "B", "B-1", 0)]
    case = Case("why?", {**WORKS, "B": Work("B", "B-1", chunks)})
    tool = FakeTool(COMPARE, Look("one"), Look("two"))
    assert [run(tool, case=case)[0].line for _ in range(2)] == ["one", "two"]
    assert store.rows == {}


def test_a_place_that_does_not_exist_is_answered_by_the_tool_and_not_saved(store):
    tool = FakeTool(COMPARE, Look("a place was not found"))
    look, _ = run(tool, action=Action(COMPARE, a=("no.py",), b=("no.py",)))
    assert "not found" in look.line and store.rows == {}


def test_a_database_that_fails_still_gives_the_result(store, caplog):
    store.broken = True
    tool = FakeTool(COMPARE, Look("one"))
    with caplog.at_level(logging.WARNING):
        assert run(tool)[0].line == "one"
    assert "could not read" in caplog.text and "could not save" in caplog.text


# ---- what a new question starts with


def known(wants="differ", case=CASE):
    state = {"need": Need(True, ("A", "B"), wants)}
    return known_findings(SavedResults("conn"), state, case)


def test_a_new_question_about_the_files_starts_with_what_was_found(store):
    run(FakeTool(COMPARE, Look("one", findings=(finding(), finding("log", NOTHING)))))
    notes = known()
    assert [f.what for f in notes.findings] == ["the step"]
    assert "earlier questions" in notes.looked[0]
    assert not notes.checked and notes.done == ()


def test_a_fact_or_an_explanation_starts_with_an_empty_page(store):
    run(FakeTool(COMPARE, Look("one", findings=(finding(),))))
    assert known("check").findings == () == known("explain").findings


def test_only_the_findings_of_the_same_files_are_known(store):
    run(FakeTool(COMPARE, Look("one", findings=(finding(),))))
    alone = Case("why?", {"B": WORKS["B"]})
    assert known(case=alone).findings == ()


def test_the_list_of_known_findings_stays_short(store):
    many = tuple(finding(f"thing {n}") for n in range(30))
    run(FakeTool(COMPARE, Look("one", findings=many)))
    assert len(known().findings) == KNOWN_FINDINGS


def test_a_comparison_made_with_an_older_table_of_settings_is_not_read_again():
    assert f"m{MATCH_VERSION}" in saved_looks.VERSIONS[COMPARE]


def test_the_notes_know_which_findings_are_from_earlier_questions(store):
    run(FakeTool(COMPARE, Look("one", findings=(finding(), finding("the seed")))))
    notes = known()
    assert notes.earlier == len(notes.findings) > 0
    assert notes.with_findings([finding("a new one")]).earlier == notes.earlier
