from collections.abc import Callable
from dataclasses import replace
from typing import Any

from labpilot.agent.action import READ
from labpilot.agent.cases import Load, case_of
from labpilot.agent.first_round import (
    first_actions,
    main_checks,
    no_numbers,
    reads_all,
)
from labpilot.agent.need import DIFFER
from labpilot.agent.place import Place
from labpilot.agent.repeats import FindRepeats, with_repeats
from labpilot.agent.run_actions import Tools, noted, run_actions
from labpilot.agent.state import State


def make_first_check_node(
    load: Load, tools: Tools, repeats: FindRepeats
) -> Callable[[State], dict[str, Any]]:
    """The first round (D179): code starts the main check, always.

    A small work is read whole ONCE, here; the steps after it get the findings and the
    code around them. `checked` says that the round ran, also when it found nothing
    and also when a model failed (then `failed` says so, and so does the answer).
    """

    def first_check_node(state: State) -> dict[str, Any]:
        case, need, notes = case_of(state, load), state["need"], state["notes"]
        whole = tuple(p for work in case.works.values() for p in work.whole())
        if state["copied"]:
            places = notes.open  # the changed functions are all there is to compare
        else:
            # The best one stands last in the notes, and a check reads it first.
            places = whole if state["fits"] else notes.open[::-1]
        if main_checks(need) == (READ,):
            # Nothing to compute: the code is opened, and the answer or the next turn
            # reads it.
            read_all = reads_all(need, case.works)
            opened = whole if read_all else places
            notes = replace(notes.with_open(opened), checked=True)
            return {"notes": notes, "read_all": read_all, **_reach(state, opened)}
        copied = state["copied"]
        actions = first_actions(need, places, case.works, copied=copied)
        done = run_actions(actions, case, tools)
        if no_numbers(need, [look for _, look in done]):
            why = replace(need, wants=DIFFER)
            actions = first_actions(why, places, case.works, copied=copied)
            done += run_actions(actions, case, tools)
        notes = with_repeats(noted(notes, done), len(notes.findings), repeats)
        # The code around the findings stays open; with no finding, the code that was
        # checked: "nothing is wrong" must be seen in the code too.
        around = tuple(p for finding in notes.findings for p in finding.places)
        notes = replace(notes, checked=True).with_open(around or places)
        return {"notes": notes, **_reach(state, places)}

    return first_check_node


def _reach(state: State, checked: tuple[Place, ...]) -> dict[str, Any]:
    """What must be read before the loop may end: the best code (choose.py), and in a
    small work or a changed copy everything that this look was about."""
    return {} if state["reach"] else {"reach": checked}
