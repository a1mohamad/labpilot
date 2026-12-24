"""D177: what the checks of the agent found, saved for every chat with the same files.

A comparison or a bug check costs one or two long calls. Its result is saved under the
exact places it read and the question it was asked, so the same check never runs twice.
Every new question about the files starts with the list of what was already found.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from dataclasses import replace

from labpilot.agent import (
    BUGS,
    DIFFER,
    IMPROVE,
    NOTHING,
    Action,
    Case,
    Look,
    Notes,
    Place,
    State,
    Tool,
)
from labpilot.api.saved import SavedResults

LOOK = "look"
# The findings of earlier questions that a new one starts with.
KNOWN_FINDINGS = 15


def look_key(tool: str, version: int, case: Case, places: Iterable[Place]) -> str:
    """The step, the files, the wording, the exact places and the question."""
    spots = sorted(f"{p.side}|{p.source}|{p.start}|{p.end}" for p in places)
    focus = " ".join(case.question.lower().split())
    digest = hashlib.sha256("\n".join([*spots, focus]).encode("utf-8")).hexdigest()
    return f"{_prefix(case)}{tool}:v{version}:{digest[:20]}"


def _prefix(case: Case) -> str:
    ids = [case.works[side].artifact_id for side in sorted(case.works)]
    return f"{LOOK}:{'+'.join(ids)}:"


class SavedTool:
    """A tool whose looks are saved. `version` is the number of its wording."""

    def __init__(self, tool: Tool, saved: SavedResults, version: int) -> None:
        self._tool = tool
        self._saved = saved
        self._version = version

    @property
    def name(self) -> str:
        return self._tool.name

    def run(self, action: Action, case: Case) -> Look:
        places = [p for work in case.works.values() for p in work.places_for(action)]
        if not places:
            return self._tool.run(action, case)
        ids = tuple(case.works[side].artifact_id for side in sorted(case.works))
        found = self._saved.get_or_make(
            self.name,
            look_key(self.name, self._version, case, places),
            ids,
            lambda: (self._tool.run(action, case),),
            # A look with a failed call must be made again (S12-18).
            worth_saving=lambda value: not value[0].failed,
        )
        return found[0]


def known_findings(saved: SavedResults, state: State, case: Case) -> Notes:
    """The notes a new question starts with: what matters of the earlier findings.

    Only for a question about a cause or a defect. A fact or an explanation is answered
    from the code, and old findings would only stand in its way. The effect of a
    finding was judged for another question, so the agent judges it again.
    """
    if state["need"].wants not in (DIFFER, BUGS, IMPROVE):
        return Notes()
    looks = [
        look
        for value in saved.read_all(_prefix(case))
        for look in value
        if isinstance(look, Look)
    ]
    findings = [f for look in looks for f in look.findings if f.effect != NOTHING]
    if not findings:
        return Notes()
    notes = Notes().with_findings(findings[:KNOWN_FINDINGS])
    line = f"findings of earlier questions about these files: {len(notes.findings)}"
    return replace(notes, looked=(line,))
