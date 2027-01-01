"""ONE CLOCK for a whole question: a person waits for the answer, not for a step.

Every step had its own limit, and nothing limited their sum: one answer took 328 seconds
(2026-12-25). Now the entry starts the clock, each model call gets only the time that is
left, and a check must leave room for what comes after it. The answer always keeps its
share: one from fewer checks is better than none, and it says what was not checked.

It covers the calls of the normal models and the turns of the agent. It does not cut a
search in the database or an embedding call; those have their own short limits.
"""

from __future__ import annotations

import math
import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

# From the question to the end of the answer, when nothing else is said (agent/mode.py).
# First guesses, to be set by measuring.
QUESTION_SECONDS = 240.0
# "Find ALL bugs" and "every difference" read all files, and the person asked for that.
EVERYTHING_SECONDS = 360.0
# What every step before the answer must leave for it.
ANSWER_SECONDS = 60.0

_ends_at: ContextVar[list[float] | None] = ContextVar("labpilot_ends_at", default=None)


@contextmanager
def question_clock(seconds: float = QUESTION_SECONDS) -> Iterator[None]:
    # A list, because a step in another thread works on a COPY of the context: only a
    # shared object lets the full check give the whole question more time. The second
    # number is the start.
    now = time.monotonic()
    token = _ends_at.set([now + seconds, now])
    try:
        yield
    finally:
        _ends_at.reset(token)


def seconds_left() -> float:
    """Until the end of the question; without a clock (an upload, a script) no limit."""
    ends = _ends_at.get()
    return math.inf if ends is None else ends[0] - time.monotonic()


def seconds_for_checks() -> float:
    """What is left before the answer must begin."""
    return seconds_left() - ANSWER_SECONDS


def last_at_least(seconds: float) -> None:
    """Counted from the question on; a clock that is longer already stays as it is."""
    ends = _ends_at.get()
    if ends is not None:
        ends[0] = max(ends[0], ends[1] + seconds)
