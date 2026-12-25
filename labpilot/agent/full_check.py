"""The FULL CHECK: the person asked for ALL bugs or EVERY difference (D178).

Code, not the agent, goes over all the files: it makes small groups, runs the same
check on each group once, and says what it did not reach. Identical copies are skipped.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any

from labpilot.agent.action import BUG_CHECK, COMPARE, Action
from labpilot.agent.cases import Load, case_of
from labpilot.agent.first_round import main_checks
from labpilot.agent.place import Place
from labpilot.agent.run_actions import Tools, noted, run_actions
from labpilot.agent.state import State
from labpilot.agent.tools import Case
from labpilot.agent.work import Work

# What one group holds of B, and how many groups one question may check. Both are first
# guesses: the quota of a day and the time of a person set them, not the code.
GROUP_TOKENS = 12_000
MAX_GROUPS = 8
# Files that stand beside the work: they are checked last.
BESIDE = frozenset(
    {"test", "tests", "example", "examples", "doc", "docs", "setup", "conftest"}
)


def make_full_check_node(load: Load, tools: Tools) -> Callable[[State], dict[str, Any]]:
    def full_check_node(state: State) -> dict[str, Any]:
        case, notes = case_of(state, load), state["notes"]
        checks = [c for c in main_checks(state["need"]) if c in (COMPARE, BUG_CHECK)]
        work = case.works.get("B") or next(iter(case.works.values()))
        # In a copy only the changed places can differ.
        places = notes.open if state["copied"] else pieces(work, GROUP_TOKENS)
        mine = [place for place in places if place.side == work.side]
        # When there is no room for all, the work itself comes first.
        mine.sort(key=lambda place: bool(BESIDE & _words(place.source)))
        groups = grouped(work, mine, GROUP_TOKENS)
        actions = [
            Action(check, places=(*group, *_partners(case, group, check, notes.open)))
            for group in groups[:MAX_GROUPS]
            for check in checks
        ]
        notes = noted(notes, run_actions(actions, case, tools))
        left = [place.label for group in groups[MAX_GROUPS:] for place in group]
        if left:
            line = f"NOT checked, because there was no room: {', '.join(left)}"
            notes = replace(notes, failed=(*notes.failed, line))
        # The code behind the findings stays open for the answer; with no finding, what
        # was checked: "nothing is wrong" must be seen in the code too.
        around = tuple(p for finding in notes.findings for p in finding.places)
        checked = tuple(place for group in groups[:MAX_GROUPS] for place in group)
        return {"notes": replace(notes.with_open(around or checked), checked=True)}

    return full_check_node


def pieces(work: Work, limit: int) -> tuple[Place, ...]:
    """Every file of a work as one place, a file over `limit` as its functions."""
    found: list[Place] = []
    for place in work.whole():
        if work.cost(place) <= limit:
            found.append(place)
            continue
        # A class that fits brings its methods with it, so they are not taken again.
        for unit in work.units_in(place.source):
            inside = any(other.covers(unit) for other in found)
            if work.cost(unit) <= limit and not inside:
                found.append(unit)
    return tuple(found)


def grouped(work: Work, places: Sequence[Place], limit: int) -> list[tuple[Place, ...]]:
    """The places in groups of at most `limit` tokens, in their order."""
    groups: list[list[Place]] = []
    used = limit + 1
    for place in places:
        cost = work.cost(place)
        if used + cost > limit:
            groups.append([])
            used = 0
        groups[-1].append(place)
        used += cost
    return [tuple(group) for group in groups]


def _partners(
    case: Case, group: Sequence[Place], check: str, opened: Sequence[Place]
) -> tuple[Place, ...]:
    """The places of A that are compared with a group of B: the changed ones of a copy,
    else the files whose names share the most words with the files of the group."""
    if check != COMPARE:
        return ()
    a = case.works["A"]
    if a.tokens <= GROUP_TOKENS:
        return a.whole()
    changed = tuple(place for place in opened if place.side == "A")
    if changed:
        return changed
    words = {w for place in group for w in _words(place.source)}
    ranked = sorted(
        pieces(a, GROUP_TOKENS), key=lambda place: -len(words & _words(place.source))
    )
    return grouped(a, ranked, GROUP_TOKENS)[0]


def _words(source: str) -> set[str]:
    return {
        w for w in source.lower().replace(".", "/").replace("_", "/").split("/") if w
    }
