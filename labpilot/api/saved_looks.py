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
    BUG_CHECK,
    BUGS,
    COMPARE,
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
from labpilot.prompts import (
    BUG_CHECK_VERSION,
    COMPARE_VERSION,
    JUDGE_BUGS_VERSION,
    MATCH_VERSION,
)

LOOK = "look"
# The findings of earlier questions that a new one starts with.
KNOWN_FINDINGS = 15
# The rules by which CODE accepts a finding: a real quote, "never does it", the votes,
# since 3 two readers of a bug check, since 4 a default that is not in use, since 5 also
# one that the same file sets again, since 6 a look says which places it read, and
# since 7 no small model throws a suspect out and "on purpose" alone drops none.
# Change it when they change: a saved "proven" of an older rule may be wrong.
RULES_VERSION = 7
# The wording and the rules of each check that is saved. A better prompt makes a new
# result, and what an older one found is not read any more: the reason for the change
# was a mistake.
VERSIONS = {
    COMPARE: f"{COMPARE_VERSION}m{MATCH_VERSION}r{RULES_VERSION}",
    BUG_CHECK: f"{BUG_CHECK_VERSION}.{JUDGE_BUGS_VERSION}r{RULES_VERSION}",
}


def look_key(tool: str, case: Case, places: Iterable[Place], who: str = "") -> str:
    """The files, the step, the wording, the exact places, the question, the readers."""
    spots = sorted(f"{p.side}|{p.source}|{p.start}|{p.end}" for p in places)
    focus = " ".join(case.brief.lower().split())
    parts = [*spots, focus, *([who] if who else [])]
    digest = hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()
    return f"{_prefix(tool, case)}{digest[:20]}"


def _prefix(tool: str, case: Case) -> str:
    ids = [case.works[side].artifact_id for side in sorted(case.works)]
    return f"{LOOK}:{'+'.join(ids)}:{tool}:v{VERSIONS[tool]}:"


class SavedTool:
    """A check whose looks are saved for every chat about the same files."""

    def __init__(self, tool: Tool, saved: SavedResults, who: str = "") -> None:
        """`who`: which readers it has, when they are not the usual ones. A look of
        weaker readers may not answer for the strong ones."""
        self._tool = tool
        self._saved = saved
        self._who = who

    @property
    def name(self) -> str:
        return self._tool.name

    def run(self, action: Action, case: Case) -> Look:
        places = [p for work in case.works.values() for p in work.places_for(action)]
        # A new upload of a rebuilt work keeps its id and repairs its text, so what was
        # read in the rebuilt text must not outlive it.
        if not places or any(work.rebuilt for work in case.works.values()):
            return self._tool.run(action, case)
        ids = tuple(case.works[side].artifact_id for side in sorted(case.works))
        found = self._saved.get_or_make(
            self.name,
            look_key(self.name, case, places, self._who),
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
        for tool in VERSIONS
        for value in saved.read_all(_prefix(tool, case))
        for look in value
        if isinstance(look, Look)
    ]
    findings = [f for look in looks for f in look.findings if f.effect != NOTHING]
    if not findings:
        return Notes()
    notes = Notes().with_findings(findings[:KNOWN_FINDINGS])
    line = f"findings of earlier questions about these files: {len(notes.findings)}"
    return replace(notes, looked=(line,), earlier=len(notes.findings))
