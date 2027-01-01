import pytest

from labpilot.agent import Need, Notes, present_sides, safe_need, settled
from labpilot.agent.action import ANALYZE, BUG_CHECK, COMPARE, READ
from labpilot.agent.first_round import (
    COPY_GROUP_TOKENS,
    COPY_GROUPS,
    WHOLE_TOKENS,
    copy_groups,
    first_actions,
    fits_whole,
    main_checks,
)
from labpilot.agent.full_check import MAX_GROUPS, grouped, pieces
from tests.fakes import work


def no_repeats(findings, since):
    return ()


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


def test_the_full_check_takes_small_files_whole_and_cuts_a_big_one_at_a_function():
    big = "\n".join(f"def f{n}():\n    return '{'x' * 300}'" for n in range(9))
    b = work("B", {"small.py": "x = 1", "big.py": big})
    found = pieces(b, 500)
    assert found[0].source == "small.py" and found[0].name == ""
    assert all(b.text(place).startswith("def f") for place in found[1:])


LONG_FUNCTION = "import x\ndef f():\n" + "    call(1, 2, 3)\n" * 300


@pytest.mark.parametrize(
    "files",
    [
        {"one_long_function.py": LONG_FUNCTION},
        {"no_headings.txt": "plain words on a line\n" * 300},
        {"script.py": "\n".join(f"step_{n} = run({n})" for n in range(300))},
    ],
    ids=["a function over the limit", "a text without headings", "no function"],
)
def test_the_full_check_loses_no_line_of_a_big_file(files):
    # A function over the limit was left out without a word: "all bugs" of a work with
    # one such file read nothing and said so nowhere (2026-12-25).
    b = work("B", files)
    ((source, text),) = files.items()
    lines = [n for p in pieces(b, 500) for n in range(p.start, p.end + 1)]
    assert lines == list(range(1, text.count("\n") + 2))


def full_check(a, b, copied=(), wants="differ"):
    """What the full check compares, and its notes."""
    from labpilot.agent.full_check import make_full_check_node
    from labpilot.agent.tools import Look

    works, seen = {"A": work("A", a), "B": work("B", b)}, []

    class Compare:
        def run(self, action, case):
            seen.append(action)
            return Look("compared")

    tools = {"compare": Compare(), "bug_check": Compare()}
    state = {
        "question": "all?",
        "need": Need(True, ("A", "B"), wants, everything=True),
        "notes": Notes(open=tuple(copied)),
        "copied": bool(copied),
        "mode": "quick",
    }
    return seen, make_full_check_node(lambda a, b: works, tools, no_repeats)(state)[
        "notes"
    ]


def test_a_reference_of_one_long_text_can_be_compared():
    seen, _ = full_check({"p.txt": "plain words on a line\n" * 4000}, {"b.py": "x = 1"})
    assert seen[0].on("A")


def test_what_the_full_check_did_not_compare_of_the_reference_is_named():
    a = {f"part{n}.py": f"x = '{'word ' * 9000}'" for n in range(4)}
    seen, notes = full_check(a, {"part1.py": "x = 1"})
    assert {place.source for place in seen[0].on("A")} == {"part1.py"}
    (line,) = notes.failed
    assert "NOT compared" in line and all(f"part{n}.py" in line for n in (0, 2, 3))


def test_each_group_of_a_copy_gets_the_changed_places_of_its_own_files():
    works, places = changed_copy(files=6, tokens=5_000)
    texts = {side: dict(one.files) for side, one in works.items()}
    seen, notes = full_check(texts["A"], texts["B"], copied=places)
    assert len(seen) > 1 and not notes.failed
    for action in seen:
        files = [{place.source for place in action.on(side)} for side in "AB"]
        assert files[0] == files[1]


def test_the_list_of_what_was_not_reached_stays_short():
    b = {f"m{n}.py": f"x = '{'y' * 35_000}'" for n in range(60)}
    _, notes = full_check({"a.py": "x = 1"}, b)
    (line,) = notes.failed
    assert "more" in line and len(line) < 1_000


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
    asked = {"question": "all", "a": "", "b": "B-1", "mode": "quick"}
    final = build_graph(graph.parts()).invoke(asked)
    (line,) = final["notes"].failed
    assert "NOT checked" in line and f"m{MAX_GROUPS + 1}.py" in line
    assert len(graph.bug_check.actions) == MAX_GROUPS


def changed_copy(files: int, tokens: int):
    """A and B with one changed function of about `tokens` tokens in each file."""
    text = {
        f"m{n}.py": f"def f():\n    return '{'word ' * tokens}'" for n in range(files)
    }
    works = {"A": work("A", text), "B": work("B", text)}
    places = [works[side].find(f"{name}::f") for name in text for side in ("A", "B")]
    return works, places


def test_the_changes_of_a_copy_are_compared_in_groups_with_both_sides():
    works, places = changed_copy(files=6, tokens=2_000)
    groups = copy_groups(places, works)
    assert [place for group in groups for place in group] == places
    assert 1 < len(groups) <= COPY_GROUPS
    for group in groups:
        assert {p.source for p in group if p.side == "A"} == {
            p.source for p in group if p.side == "B"
        }


def test_a_big_copy_gets_bigger_groups_and_never_more_of_them():
    works, places = changed_copy(files=30, tokens=2_000)
    groups = copy_groups(places, works)
    assert len(groups) <= COPY_GROUPS and sum(map(len, groups)) == 60


def test_a_small_copy_is_one_comparison_and_so_is_every_other_pair():
    works, places = changed_copy(files=3, tokens=100)
    assert sum(works[p.side].cost(p) for p in places) < COPY_GROUP_TOKENS
    need = Need(True, ("A", "B"), "differ")
    assert len(first_actions(need, places, works, copied=True)) == 1
    works, places = changed_copy(files=6, tokens=2_000)
    assert len(first_actions(need, places, works)) == 1


def test_the_two_places_of_one_change_stay_together_when_only_b_has_the_line():
    works, places = changed_copy(files=2, tokens=8_000)
    swapped = [places[1], places[0], places[2], places[3]]  # B is named first
    assert [len(group) for group in copy_groups(swapped, works)] == [2, 2]


def test_all_changes_of_one_file_stay_in_one_comparison():
    code = "\n\n".join(f"def {n}():\n    return '{'word ' * 5_000}'" for n in "fg")
    text = {"m0.py": code, "m1.py": code}
    works = {"A": work("A", text), "B": work("B", text)}
    places = [
        works[side].find(f"{name}::{unit}")
        for name in text
        for unit in "fg"
        for side in ("A", "B")
    ]
    groups = copy_groups(places, works)
    assert [{place.source for place in group} for group in groups] == [
        {"m0.py"},
        {"m1.py"},
    ]


@pytest.mark.parametrize("wants", ["results", "explain", "check"])
def test_only_bugs_and_differences_have_a_complete_list(wants):
    # "List all results" went to the full check, which has no tool for numbers: nothing
    # was read, and the answer was written from nothing (2026-12-25).
    need = Need(True, ("A", "B"), wants, everything=True)
    assert settled(need, ("A", "B")).everything is False
    kept = Need(True, ("A", "B"), "differ", everything=True)
    assert settled(kept, ("A", "B")).everything is True
