"""Nothing that is proven gets lost in the last step.

In the saved runs the checks found 46 causes of the keys, and the answer left out 5 of
them (M105). So a decision model looks at each proven finding of THIS question, and code
adds the ones that the answer does not name, with their real lines. No model writes
anything here, so nothing can be invented.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from labpilot.agent import CHANGES, PROVEN, Finding, Notes
from labpilot.ingest import Chunk
from labpilot.llm import AllFreeTiersExhausted, DecisionModel, decide_with, yes_no
from labpilot.prompts import (
    BELONGS,
    BELONGS_NO,
    BELONGS_YES,
    NAMED,
    NAMED_NO,
    NAMED_YES,
    assign_ids,
    left_out_text,
    resolve,
)

logger = logging.getLogger(__name__)

LEFT_OUT_MODELS = (DecisionModel("GOOGLE", "gemini-decision-2"),)
# Below this chance a finding is not in the answer. Low on purpose: a finding that is
# told twice makes the answer worse.
NOT_NAMED_BELOW = 0.2
BELONGS_FROM = 0.7
# More would turn the end of the answer into a second report.
MOST_ADDED = 4
LEFT_OUT_SECONDS = 5.0
# What one question of the decision model shows of a finding.
FINDING_CHARS = 300
HEAD = "**Also proven in the code** (the checks found it, and it is not named above)"


def _candidates(notes: Notes) -> list[Finding]:
    """The proven findings of this question that change the result, in their order.
    What an earlier question found is old news, and the answer leaves it out rightly."""
    mine = notes.findings[notes.earlier :]
    return [
        one for one in mine if one.sure == PROVEN and one.effect == CHANGES and one.how
    ]


def left_out(question: str, answer: str, notes: Notes) -> tuple[Finding, ...]:
    found = _candidates(notes)
    if not found:
        return ()
    asked = {}
    for n, one in enumerate(found):
        text = " ".join(one.what.split())[:FINDING_CHARS]
        asked[f"named{n}"] = yes_no(
            NAMED.format(finding=text), yes=NAMED_YES, no=NAMED_NO
        )
        asked[f"belongs{n}"] = yes_no(
            BELONGS.format(finding=text), yes=BELONGS_YES, no=BELONGS_NO
        )
    try:
        got = decide_with(
            LEFT_OUT_MODELS,
            left_out_text(question, answer),
            asked,
            total_seconds=LEFT_OUT_SECONDS,
        ).answers
    except AllFreeTiersExhausted:
        return ()  # the answer is complete without this help
    missing = [
        one
        for n, one in enumerate(found)
        if got[f"named{n}"].value < NOT_NAMED_BELOW
        and got[f"belongs{n}"].value >= BELONGS_FROM
    ]
    logger.info("left out of the answer: %d of %d", len(missing), len(found))
    return tuple(missing[:MOST_ADDED])


def with_left_out(
    answer: str, findings: Sequence[Finding], chunks: tuple[Chunk, ...]
) -> str:
    """The answer, and behind it one line for each of these findings."""
    if not findings:
        return answer
    lines = []
    for one in findings:
        shown = "; ".join(
            f"{proof.place.side}: {_cited(proof.place.side, proof.quote, chunks)}"
            for proof in one.proofs
        )
        lines.append(f"- {one.what.rstrip('.')}. {one.how.rstrip('.')}. {shown}")
    return "\n".join([answer.rstrip(), "", HEAD, *lines])


def _cited(side: str, quote: str, chunks: tuple[Chunk, ...]) -> str:
    """The line as a citation that the page can open; the bare line when its part was
    not among those that the answer read."""
    for name in assign_ids(chunks):
        if name.startswith(f"{side}-") and resolve(name, quote, chunks) is not None:
            return f'[{name} "{quote}"]'
    return f"`{quote}`"
