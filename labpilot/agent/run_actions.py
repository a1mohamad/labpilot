"""Run the actions of one turn at the same time, and put what they gave in the notes."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from labpilot.agent.action import Action
from labpilot.agent.notes import Notes
from labpilot.agent.tools import Case, Look, Tool
from labpilot.timing import in_this_context

Tools = Mapping[str, Tool]
# Each check asks two or three models. A turn starts at most three, but the full check
# has up to sixteen, and that many calls at one moment break a VPN and a free quota.
ACTIONS_AT_ONCE = 4


def run_actions(
    actions: Sequence[Action], case: Case, tools: Tools
) -> list[tuple[Action, Look]]:
    def run(action: Action) -> Look:
        tool = tools.get(action.tool)
        if tool is None:
            return Look(f"{action.tool}: there is no such tool here")
        return tool.run(action, case)

    if not actions:
        return []
    with ThreadPoolExecutor(min(len(actions), ACTIONS_AT_ONCE)) as pool:
        looks = list(pool.map(in_this_context(run), actions))
    return list(zip(actions, looks, strict=True))


def noted(notes: Notes, done: Sequence[tuple[Action, Look]]) -> Notes:
    """The notes with every look: what was done, what was found, what is open now, and
    what did not work. "Did not work" is never written as "nothing found"."""
    for action, look in done:
        notes = notes.with_look(action.key, look.line)
        notes = notes.with_findings(look.findings).with_open(look.places)
        if look.failed:
            notes = replace(notes, failed=(*notes.failed, look.line))
    return notes
