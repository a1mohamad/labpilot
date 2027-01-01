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
from labpilot.agent.first_round import by_file, main_checks
from labpilot.agent.mode import mode_named
from labpilot.agent.place import Place
from labpilot.agent.repeats import FindRepeats, with_repeats
from labpilot.agent.run_actions import Tools, noted, run_actions
from labpilot.agent.state import State
from labpilot.agent.tools import Case
from labpilot.agent.work import Work
from labpilot.clock import EVERYTHING_SECONDS, last_at_least

# What one group holds of B, and how many groups one question may check. Both are first
# guesses: the quota of a day and the time of a person set them, not the code.
GROUP_TOKENS = 12_000
MAX_GROUPS = 8
# How many places the line about what was not reached names.
NAMED = 15
# Files that stand beside the work: they are checked last.
BESIDE = frozenset(
    {"test", "tests", "example", "examples", "doc", "docs", "setup", "conftest"}
)


def make_full_check_node(
    load: Load, tools: Tools, repeats: FindRepeats
) -> Callable[[State], dict[str, Any]]:
    def full_check_node(state: State) -> dict[str, Any]:
        last_at_least(EVERYTHING_SECONDS)
        case, notes = case_of(state, load), state["notes"]
        checks = [c for c in main_checks(state["need"]) if c in (COMPARE, BUG_CHECK)]
        work = case.works.get("B") or next(iter(case.works.values()))
        # In a copy only the changed places can differ.
        changed = notes.open if state["copied"] else ()
        places = changed or pieces(work, GROUP_TOKENS)
        mine = [place for place in places if place.side == work.side]
        # When there is no room for all, the work itself comes first.
        mine.sort(key=lambda place: bool(BESIDE & _words(place.source)))
        groups = grouped(work, mine, GROUP_TOKENS)
        actions = [
            Action(check, places=(*group, *_partners(case, group, check, changed)))
            for group in groups[:MAX_GROUPS]
            for check in checks
        ]
        looked = noted(notes, run_actions(actions, case, tools))
        notes = with_repeats(looked, len(notes.findings), repeats)
        left = [place for group in groups[MAX_GROUPS:] for place in group]
        # With a loop behind it this code is still read, or named at the end (think.py).
        if left and not mode_named(state.get("mode")).rounds:
            line = f"NOT checked, because there was no room: {_named(left)}"
            notes = replace(notes, failed=(*notes.failed, line))
        if COMPARE in checks and not changed:
            seen = {place for action in actions for place in action.on("A")}
            of_a = pieces(case.works["A"], GROUP_TOKENS)
            if unseen := [place for place in of_a if place not in seen]:
                line = f"NOT compared, because there was no room: {_named(unseen)}"
                notes = replace(notes, failed=(*notes.failed, line))
        # The code behind the findings stays open for the answer; with no finding, what
        # was checked: "nothing is wrong" must be seen in the code too.
        around = tuple(p for finding in notes.findings for p in finding.places)
        checked = tuple(place for group in groups[:MAX_GROUPS] for place in group)
        notes = replace(notes.with_open(around or checked), checked=True)
        return {"notes": notes, "reach": tuple(places)}

    return full_check_node


def pieces(work: Work, limit: int) -> tuple[Place, ...]:
    """Every file of a work as one place, a file over `limit` in parts. No line is left
    out: "all bugs" may not pass over a long function in silence."""
    found: list[Place] = []
    for place in work.whole():
        fits = work.cost(place) <= limit
        found += [place] if fits else work.split(place.source, limit)
    return tuple(found)


def _named(places: Sequence[Place]) -> str:
    """The places by their names, a long list cut: the answer reads this line."""
    more = f" and {len(places) - NAMED} more" if len(places) > NAMED else ""
    return ", ".join(place.label for place in places[:NAMED]) + more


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
    case: Case, group: Sequence[Place], check: str, changed: Sequence[Place]
) -> tuple[Place, ...]:
    """The places of A that are compared with a group of B: in a copy the changed ones
    of the same files, else the files whose names share the most words with these."""
    if check != COMPARE:
        return ()
    a = case.works["A"]
    if a.tokens <= GROUP_TOKENS:
        return a.whole()
    twins = [p for file in by_file(changed) if {*file} & {*group} for p in file]
    if of_a := tuple(place for place in twins if place.side == "A"):
        return of_a
    words = {w for place in group for w in _words(place.source)}
    ranked = sorted(
        pieces(a, GROUP_TOKENS), key=lambda place: -len(words & _words(place.source))
    )
    return grouped(a, ranked, GROUP_TOKENS)[0]


def _words(source: str) -> set[str]:
    return {
        w for w in source.lower().replace(".", "/").replace("_", "/").split("/") if w
    }
