"""Which situation is a chat question in? One small call before the answer (M104)."""

from __future__ import annotations

import logging
from collections.abc import Sequence

from labpilot.llm import AllFreeTiersExhausted, DecisionModel, decide_with, yes_no
from labpilot.prompts import (
    FALSE_CLAIM,
    MAY_HAVE_CHANGED,
    MISSING_FILE,
    NOBODY_KNOWS,
    SITUATIONS,
    TASTE,
    UNCLEAR,
    situation_text,
)

logger = logging.getLogger(__name__)

SITUATION_MODELS = (
    DecisionModel("GOOGLE", "gemini-decision-2"),
    DecisionModel("GOOGLE", "gemini-decision-1"),
)
# From this chance on, a situation counts. Measured on 72 examples that are in no test
# case (M104): with these numbers no normal question got a paragraph.
CUTOFFS = {
    "gemini-decision-2": {
        FALSE_CLAIM: 0.76,
        MISSING_FILE: 0.92,
        UNCLEAR: 0.64,
        NOBODY_KNOWS: 0.88,
        TASTE: 0.9,
        MAY_HAVE_CHANGED: 0.6,
    },
    "gemini-decision-1": {
        FALSE_CLAIM: 0.91,
        MISSING_FILE: 0.94,
        UNCLEAR: 0.88,
        NOBODY_KNOWS: 0.9,
        TASTE: 0.88,
        MAY_HAVE_CHANGED: 0.7,
    },
}
# The answer waits for this call, and it is only a help.
SITUATION_SECONDS = 5.0

_ASKED = {name: yes_no(s.ask, yes=s.yes, no=s.no) for name, s in SITUATIONS.items()}


def chat_situations(
    question: str,
    history: Sequence[str] = (),
    last_answer: str = "",
    *,
    files_open: bool = False,
) -> tuple[str, ...]:
    """The names of the situations that fit; () for a normal question, and also when no
    decision model answers: then the instruction is the general one."""
    text = situation_text(question, history, last_answer, files_open=files_open)
    try:
        got = decide_with(
            SITUATION_MODELS, text, _ASKED, total_seconds=SITUATION_SECONDS
        )
    except AllFreeTiersExhausted:
        return ()
    limits = CUTOFFS[got.model.model]
    found = [name for name in SITUATIONS if got.answers[name].value >= limits[name]]
    if files_open and MISSING_FILE in found:
        found.remove(MISSING_FILE)
    # Without the file, or without knowing the wish, nothing else can be said: a
    # question like "is my config right?" also looks unclear and unknowable.
    for alone in (MISSING_FILE, UNCLEAR):
        if alone in found:
            found = [alone]
    logger.info("chat situation: %s (%s)", found or "a normal question", got.model.name)
    return tuple(found)
