"""The verdicts of the SECOND READER about the main findings.

It never throws a finding out. A panel of critics removed half of the true findings of
another work (Creed: 39 to 18), and a judge of ours once called a true one "intended". A
doubt is told as a doubt.
"""

from __future__ import annotations

from dataclasses import replace

from labpilot.agent._schema import counted, list_of, object_of, one_line, rows
from labpilot.agent.errors import BugsError
from labpilot.agent.finding import (
    BUG,
    CHANGES,
    MAY_CHANGE,
    NOTHING,
    PROBABLE,
    PROVEN,
    READERS_WHO_PROVE,
    Finding,
)
from labpilot.agent.work import Works

CHECK_TOOL_NAME = "check_findings"
REAL, SMALL, NOT_PROVEN, WRONG = "real", "small", "not proven", "wrong"
CHECK_VERDICTS = (REAL, SMALL, NOT_PROVEN, WRONG)

# (the verdict, the reason)
Verdict = tuple[str, str]


def check_schema() -> dict[str, object]:
    text = {"type": "string"}
    line = 'for "wrong": the line that shows it, letter by letter'
    fields = {
        "n": {"type": "integer"},
        "example": {**text, "description": "a tiny input, followed through the code"},
        "reason": text,
        "line": {**text, "description": line},
        "verdict": {"type": "string", "enum": list(CHECK_VERDICTS)},
    }
    verdicts = list_of(fields, ["n", "example", "reason", "line", "verdict"])
    return object_of({"verdicts": verdicts}, ["verdicts"])


def read_checks(
    arguments: dict[str, object], *, count: int, works: Works
) -> dict[int, Verdict]:
    """The verdicts by the place of the finding (0, 1, ...). "Wrong" without a real line
    is only a doubt without a proof."""
    verdicts: dict[int, Verdict] = {}
    for item in rows(arguments.get("verdicts")):
        place, verdict = counted(item.get("n"), count), item.get("verdict")
        if place is None or verdict not in CHECK_VERDICTS:
            continue
        line = item.get("line")
        shown = isinstance(line, str) and any(w.proof(line) for w in works.values())
        if verdict == WRONG and not shown:
            verdict = NOT_PROVEN
        verdicts[place] = (verdict, one_line(item.get("reason")))
    if count and not verdicts:
        raise BugsError("the second reader gave no verdict")
    return verdicts


def after_check(finding: Finding, verdict: Verdict | None) -> Finding:
    """The finding as it may be told now. Without a verdict it stays as it is.

    "Real" alone proves nothing: this reader is the same model that found it. It counts
    when several readers reported the finding on their own and no judge denied it (then
    its effect was lowered, act.py)."""
    if verdict is None:
        return finding
    said, reason = verdict
    if said == REAL:
        agreed = finding.readers >= READERS_WHO_PROVE and finding.effect == CHANGES
        proves = agreed and finding.sure == PROBABLE
        return replace(finding, sure=PROVEN) if proves else finding
    if said == SMALL:
        return replace(finding, effect=NOTHING)
    effect = MAY_CHANGE if finding.effect == CHANGES else finding.effect
    if said == NOT_PROVEN and finding.kind != BUG:
        # Two copied lines show the difference; only what it does is not shown.
        return replace(finding, effect=effect)
    doubt = f"a second reader doubts it: {reason}" if reason else "a doubt"
    how = f"{finding.how.rstrip('.')} ({doubt})" if finding.how else ""
    return replace(finding, sure=PROBABLE, effect=effect, how=how)
