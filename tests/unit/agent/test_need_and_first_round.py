import pytest

from labpilot.agent import Need, present_sides, safe_need, settled
from labpilot.agent.action import ANALYZE, BUG_CHECK, COMPARE, READ
from labpilot.agent.first_round import WHOLE_TOKENS, fits_whole, main_checks
from labpilot.agent.full_check import MAX_GROUPS, grouped, pieces
from tests.fakes import work


def test_a_filled_slot_is_a_side_that_is_there():
    assert present_sides("A-1", "") == ("A",) and present_sides("", "") == ()


def test_when_nobody_could_decide_everything_is_read():
    assert safe_need(("A", "B")) == Need(True, ("A", "B"), "differ")
    assert safe_need(("B",)).wants == "bugs" and safe_need(("A",)).wants == "explain"
    assert safe_need(()).files is False


@pytest.mark.parametrize("wants", ["bugs", "improve", "differ"])
def test_a_reference_alone_is_explained_and_never_checked(wants):
    assert settled(Need(True, ("A",), wants), ("A", "B")).wants == "explain"


def test_one_work_has_nothing_to_differ_from():
    assert settled(Need(True, ("B",), "differ"), ("B",)).wants == "bugs"


def test_a_side_without_a_file_is_never_kept():
    assert settled(Need(True, ("A", "B"), "check"), ("B",)).sides == ("B",)
    assert settled(Need(True, (), "check"), ("A", "B")).sides == ("A", "B")


@pytest.mark.parametrize(
    ("sides", "wants", "checks"),
    [
        (("A", "B"), "differ", (COMPARE,)),
        (("A", "B"), "bugs", (COMPARE, BUG_CHECK)),
        (("A", "B"), "improve", (COMPARE,)),
        (("A", "B"), "check", (READ,)),
        (("B",), "bugs", (BUG_CHECK,)),
        (("B",), "improve", (BUG_CHECK,)),
        (("B",), "explain", (READ,)),
        (("A",), "explain", (READ,)),
        (("A", "B"), "results", (ANALYZE,)),
    ],
)
def test_every_question_has_its_main_check(sides, wants, checks):
    assert main_checks(Need(True, sides, wants)) == checks


def test_two_works_are_read_whole_only_under_the_limit():
    # CHARS_PER_TOKEN is 3, so 90,000 characters are 30,000 tokens.
    small = work("A", {"a.py": "x" * 60_000})
    assert fits_whole({"A": small, "B": work("B", {"b.py": "x" * 29_000})})
    assert not fits_whole({"A": small, "B": work("B", {"b.py": "x" * 31_000})})
    assert WHOLE_TOKENS == 30_000


def test_the_full_check_takes_small_files_whole_and_a_big_one_by_its_functions():
    big = "\n".join(f"def f{n}():\n    return '{'x' * 300}'" for n in range(9))
    b = work("B", {"small.py": "x = 1", "big.py": big})
    found = pieces(b, 500)
    assert found[0].source == "small.py" and found[0].name == ""
    assert [place.name for place in found[1:]] == [f"f{n}" for n in range(9)]


def test_the_groups_hold_every_piece_once_and_stay_under_the_limit():
    big = "\n".join(f"def f{n}():\n    return '{'x' * 300}'" for n in range(9))
    b = work("B", {"big.py": big})
    places = pieces(b, 500)
    groups = grouped(b, places, 500)
    assert [place for group in groups for place in group] == list(places)
    assert all(sum(map(b.cost, group)) <= 500 for group in groups) and len(groups) > 2


def test_what_the_full_check_did_not_reach_is_named():
    from labpilot.agent import build_graph
    from tests.fakes import Graph

    files = {f"m{n}.py": "x = '" + "y" * 35_000 + "'" for n in range(MAX_GROUPS + 2)}
    graph = Graph(b=work("B", files))
    graph.need = Need(True, ("B",), "bugs", everything=True)
    final = build_graph(graph.parts()).invoke({"question": "all", "a": "", "b": "B-1"})
    (line,) = final["notes"].failed
    assert "NOT checked" in line and f"m{MAX_GROUPS + 1}.py" in line
    assert len(graph.bug_check.actions) == MAX_GROUPS
