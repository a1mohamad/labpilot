"""Which situation is a chat question in? One small call before the answer (M104)."""

from __future__ import annotations

import logging
from collections.abc import Sequence

from labpilot.llm import (
    AllFreeTiersExhausted,
    decide_with,
    limits,
    models_for,
    yes_no,
)
from labpilot.prompts import (
    MISSING_FILE,
    SITUATIONS,
    UNCLEAR,
    situation_text,
)

logger = logging.getLogger(__name__)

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
            models_for("situation"), text, _ASKED, total_seconds=SITUATION_SECONDS
        )
    except AllFreeTiersExhausted:
        return ()
    of = limits("situation", got.model)
    found = [name for name in SITUATIONS if got.answers[name].value >= of[name]]
    if files_open and MISSING_FILE in found:
        found.remove(MISSING_FILE)
    # Without the file, or without knowing the wish, nothing else can be said: a
    # question like "is my config right?" also looks unclear and unknowable.
    for alone in (MISSING_FILE, UNCLEAR):
        if alone in found:
            found = [alone]
    logger.info("chat situation: %s (%s)", found or "a normal question", got.model.name)
    return tuple(found)
