"""What the readers and the investigator may write: only real lines and real names."""

import pytest

from labpilot.agent import (
    BUG,
    DIFFERENCE,
    TurnError,
    plan_schema,
    read_plan,
    read_report,
    report_schema,
)
from labpilot.agent.action import LINKS, READ, SEARCH, TEXT_SEARCH
from labpilot.agent.finding import NOT_KNOWN, PROVEN
from tests.fakes import A_CODE, B_CODE, work

WORKS = {"A": work("A", {"a.py": A_CODE}), "B": work("B", {"b.py": B_CODE})}
PIECES = {side: one.whole() for side, one in WORKS.items()}
FINE = {"side": "B", "line": "return x * RATE", "step": "it multiplies"}
RATE = {
    "a_line": "RATE = 0.1",
    "b_line": "RATE = 0.5",
    "what": "the rate",
    "how": "it learns faster",
    "effect": "changes",
}


def report(works=WORKS, finds=True, **given):
    pieces = {side: PIECES[side] for side in works}
    return read_report(given, works=works, pieces=pieces, finds=finds, found_by="job")


# ---- the report of a reader


def test_a_difference_with_both_lines_is_proven_by_the_code():
    (one,) = report(findings=[RATE]).findings
    assert (one.kind, one.sure) == (DIFFERENCE, PROVEN)


def test_a_mistake_of_b_on_its_own_is_only_a_suspect_until_a_judge_reads_it():
    only_b = {**RATE, "a_line": "", "missing_in": "none"}
    (one,) = report(findings=[only_b]).findings
    assert (one.kind, one.sure) == (BUG, NOT_KNOWN)
    (alone,) = report({"B": WORKS["B"]}, findings=[RATE]).findings
    assert alone.kind == BUG and alone.a is None


def test_a_line_of_the_reference_alone_is_no_finding():
    """A alone is the source that the person trusts (D106)."""
    only_a = {**RATE, "b_line": "", "missing_in": "none"}
    assert report(findings=[only_a], fine=[FINE]).findings == ()


def test_a_step_without_a_real_line_is_no_step():
    made_up = {**FINE, "line": "return x / 0"}
    assert [one.step for one in report(fine=[made_up, FINE]).fine] == ["it multiplies"]


@pytest.mark.parametrize(
    "given",
    [
        {},
        {"findings": [], "fine": [], "need": []},
        {"findings": [{**RATE, "a_line": "x = 1", "b_line": "y = 1"}], "fine": []},
        {"fine": "nothing"},
    ],
)
def test_an_empty_report_is_refused_and_the_next_model_is_asked(given):
    with pytest.raises(TurnError):
        report(**given)


def test_what_changes_nothing_is_no_finding():
    small = {**RATE, "effect": "changes nothing"}
    assert report(findings=[small], fine=[FINE]).findings == ()


def test_the_word_none_in_the_list_is_no_finding():
    assert report(findings=[{**RATE, "what": "None."}], fine=[FINE]).findings == ()


def test_each_need_becomes_the_action_of_its_tool():
    needs = [
        {"tool": "read", "side": "B", "name": "b.py::train"},
        {"tool": "read", "side": "B", "name": "b.py::train"},
        {"tool": "follow_links", "side": "A", "name": "train"},
        {"tool": "text_search", "side": "B", "name": "clip"},
        {"tool": "delete", "side": "B", "name": "b.py"},
        {"tool": "read", "side": "C", "name": "c.py"},
    ]
    found = report(need=needs).needs
    assert [one.tool for one in found] == [READ, LINKS, TEXT_SEARCH]
    assert found[0].b == ("b.py::train",) and found[1].a == ("train",)
    assert found[2].text == "clip" and found[2].b and not found[2].a


def test_an_explanation_has_no_place_for_a_finding():
    assert "findings" not in report_schema(("B",), finds=False)["properties"]
    given = report(finds=False, findings=[RATE], fine=[FINE])
    assert given.findings == () and len(given.fine) == 1


def test_a_reader_of_one_work_is_not_asked_for_the_other_one():
    item = report_schema(("B",), finds=True)["properties"]["findings"]["items"]
    assert "b_line" in item["required"]
    assert not {"a_line", "a_piece", "missing_in", "look_for"} & {*item["properties"]}


def test_a_reader_may_ask_for_the_four_tools_that_only_read():
    need = report_schema(("A", "B"), finds=True)["properties"]["need"]["items"]
    names = need["properties"]["tool"]["enum"]
    assert {*names} == {READ, LINKS, TEXT_SEARCH, SEARCH}


# ---- the plan of the investigator


def plan(most=4, findings=2, **given):
    given = {"explains": [], "missing": "", "jobs": [], **given}
    return read_plan(given, works=WORKS, findings=findings, most=most)


def test_a_job_begins_at_the_real_places_that_it_names():
    names = ["B b.py::train", "a.py", "train", "no_such.py"]
    (one,) = plan(jobs=[{"title": "t", "job": "follow it", "begin": names}]).jobs
    assert [place.label for place in one.places] == [
        "B b.py · train",
        "A a.py",
        "A a.py · train",
    ]


def test_there_are_never_more_jobs_than_there_is_room_for():
    jobs = [{"title": f"{n}", "job": f"way {n}", "begin": []} for n in range(9)]
    assert len(plan(most=4, jobs=jobs).jobs) == 4
    assert plan(most=0, jobs=jobs).jobs == ()


def test_what_explains_the_question_must_name_a_finding_that_exists():
    chains = [
        {"findings": [1, 7], "chain": "so it is"},
        {"findings": [9], "chain": "an opinion"},
        {"findings": [], "chain": "a feeling"},
    ]
    (one,) = plan(explains=chains).chains
    assert one.findings == (0,) and one.text == "so it is"


@pytest.mark.parametrize("given", [{"explains": None}, {"jobs": None}])
def test_a_plan_without_its_lists_is_refused(given):
    with pytest.raises(TurnError):
        plan(**given)


@pytest.mark.parametrize(
    ("said", "kept"),
    [
        ("release.sh", "release.sh"),
        ("b.py", ""),
        ("train", ""),
        ("None.", ""),
        ("", ""),
    ],
)
def test_only_what_no_work_has_is_told_as_not_here(said, kept):
    assert plan(not_here=said).not_here == kept


def test_the_last_turn_is_not_asked_for_jobs():
    assert "jobs" not in plan_schema(last=True)["properties"]
    assert "jobs" in plan_schema(last=False)["required"]
