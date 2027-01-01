"""Which findings do NOT belong to what the person asked? A small decision model sorts.

"Where does the nan come from?" was answered with seven other true problems. Nothing is
thrown away here: what does not belong is told in one line at the end.
"""

from __future__ import annotations

import logging

from labpilot.agent import BUGS, DIFFER, RESULT, Case, Notes
from labpilot.llm import AllFreeTiersExhausted, decide_with, limits, models_for, yes_no
from labpilot.prompts import BELONGS, BELONGS_NO, BELONGS_YES, belongs_text

logger = logging.getLogger(__name__)

SECONDS = 8.0


def not_about_the_question(case: Case, notes: Notes) -> frozenset[int]:
    """The numbers of the findings that surely do not belong. Nobody answers: none."""
    asked = [n for n, f in enumerate(notes.findings) if f.kind != RESULT]
    if case.wants not in (DIFFER, BUGS) or len(asked) < 2:
        return frozenset()
    lines = [f"{notes.findings[n].what} {notes.findings[n].how}" for n in asked]
    questions = {
        f"b{at}": yes_no(BELONGS.format(n=at), yes=BELONGS_YES, no=BELONGS_NO)
        for at in range(len(asked))
    }
    try:
        got = decide_with(
            models_for("belongs"),
            belongs_text(case.brief, lines),
            questions,
            total_seconds=SECONDS,
        )
    except AllFreeTiersExhausted:
        logger.warning("nobody sorted the findings, all of them count")
        return frozenset()
    least = limits("belongs", got.model)["belongs"]
    behind = {n for chain in notes.chains for n in chain.findings}
    out = frozenset(
        n
        for at, n in enumerate(asked)
        # What the investigator tied to the question stays, whatever the chance is.
        if n not in behind and got.answers[f"b{at}"].value < least
    )
    logger.info("%d of %d findings are not about the question", len(out), len(asked))
    # When nothing belongs, the sorting says nothing.
    return out if len(out) < len(asked) else frozenset()
