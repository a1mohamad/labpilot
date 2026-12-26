"""Throw out the suspects that misread the code, before the judges see them (M107).

The reader of a bug check gives everything it is not sure about, and each judge works an
example for every suspect: the slowest calls of a question. On 44 suspects with a proven
truth one small question to a decision model kept all 30 true ones and threw out 10 of
the 14 false ones, in half a second. It is no judge: what it keeps is not proven.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from labpilot.llm import AllFreeTiersExhausted, DecisionModel, decide_with, yes_no
from labpilot.prompts import DOES_IT, DOES_IT_NO, DOES_IT_YES, Part, screen_text

logger = logging.getLogger(__name__)

# Only the model that was measured: Decision 1 threw out half as many.
SCREEN_MODELS = (DecisionModel("GOOGLE", "gemini-decision-2"),)
# Below this chance the code does not do what the suspect says. Low on purpose: a real
# bug that is thrown out here is lost.
DOES_NOT_BELOW = 0.3
SCREEN_SECONDS = 6.0


def misread(
    question: str, parts: Sequence[Part], suspects: Sequence[str]
) -> frozenset[int]:
    """The numbers of the suspects that surely misread the code."""
    asked = {
        str(n): yes_no(DOES_IT.format(n=n), yes=DOES_IT_YES, no=DOES_IT_NO)
        for n in range(len(suspects))
    }
    try:
        got = decide_with(
            SCREEN_MODELS,
            screen_text(question, parts, suspects),
            asked,
            total_seconds=SCREEN_SECONDS,
        ).answers
    except AllFreeTiersExhausted:
        return frozenset()  # then the judges read all of them, as before
    found = frozenset(int(n) for n, a in got.items() if a.value < DOES_NOT_BELOW)
    logger.info("screen: %d of %d suspects misread the code", len(found), len(suspects))
    return found
