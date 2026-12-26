"""Ask the decision models one after the other until one answers.

One call can fail for many small reasons: a minute that is full, a busy server, a key
that rests. So this walks the models in the order the caller gives, and for a Google
model its keys: each Google project has its own 50,000 input tokens and 200 calls a
minute. A key with no room is not asked at all. When nothing answers in time it raises
AllFreeTiersExhausted, like the chat client, and the caller asks a normal model.
"""

from __future__ import annotations

import itertools
import json
import logging
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from labpilot.llm._rooms import book, with_margin
from labpilot.llm.contracts import Attempt
from labpilot.llm.decisions.allowance import spend, why_not
from labpilot.llm.decisions.client import Answer, DecisionModel, decide, on_key
from labpilot.llm.errors import AllFreeTiersExhausted, LLMError
from labpilot.llm.registry import GOOGLE_KEYS
from labpilot.timing import log_call
from labpilot.tokens import estimate_tokens

logger = logging.getLogger(__name__)

# Google's free limits, for each project and model
# (https://aistudio.google.com/docs/rate-limits, read 2026-12-22).
TOKENS_A_MINUTE = 50_000
CALLS_A_MINUTE = 200

# A small call takes about 1 s. A slow one is given up, because a normal model needs
# only a few seconds for the same job.
CALL_SECONDS = 6.0
CONNECT_SECONDS = 4.0
TOTAL_SECONDS = 12.0
# The request itself is wrong, or the model is gone: another key cannot help.
REFUSED = frozenset({400, 404})
# How many keys of one model are tried before the next model.
KEYS_A_MODEL = 2

# Every call starts at the next key, so the keys share the work.
_turn = itertools.count()


@dataclass(frozen=True, slots=True)
class Decided:
    """The answers, and the model that gave them: a cutoff belongs to one model."""

    model: DecisionModel
    answers: Mapping[str, Answer]


def decide_with(
    models: Sequence[DecisionModel],
    text: str,
    questions: Mapping[str, dict],
    *,
    total_seconds: float = TOTAL_SECONDS,
) -> Decided:
    started = time.monotonic()
    tokens = with_margin(estimate_tokens(text) + estimate_tokens(json.dumps(questions)))
    attempts: list[Attempt] = []
    for place, model in enumerate(models):
        if why := why_not(model, tokens):
            attempts.append(Attempt(place, model.name, why))
            continue
        for asked in _on_its_keys(model, tokens, attempts, place):
            left = total_seconds - (time.monotonic() - started)
            if left <= 0:
                break
            wait = (min(CONNECT_SECONDS, left), min(CALL_SECONDS, left))
            spend(asked, tokens)
            try:
                answers = decide(asked, text, questions, timeout=wait)
            except LLMError as exc:
                logger.warning("%s", exc)
                attempts.append(Attempt(place, asked.name, str(exc)))
                if exc.status in REFUSED:
                    break  # this model refuses the request itself, on every key
                continue
            _log(started, asked, len(attempts))
            return Decided(asked, answers)
    _log(started, None, len(attempts))
    raise AllFreeTiersExhausted(tuple(attempts))


def _on_its_keys(
    model: DecisionModel, tokens: int, attempts: list[Attempt], place: int
):
    """The model on up to KEYS_A_MODEL keys that have room; not Google: as it is."""
    if model.provider != "GOOGLE" or model.key:
        yield model
        return
    first, given = next(_turn), 0
    for n in range(len(GOOGLE_KEYS)):
        key = GOOGLE_KEYS[(first + n) % len(GOOGLE_KEYS)]
        wait = book(
            f"{key}:{model.model}",
            tokens=tokens,
            token_limit=TOKENS_A_MINUTE,
            request_limit=CALLS_A_MINUTE,
        )
        if wait > 0:
            why = f"{key} has no room for {wait:.0f}s"
            attempts.append(Attempt(place, model.name, why))
            continue
        yield on_key(model, key)
        given += 1
        if given >= KEYS_A_MODEL:
            return


def _log(started: float, model: DecisionModel | None, failed: int) -> None:
    log_call(
        tool="decision",
        seconds=time.monotonic() - started,
        tier=None if model is None else 0,
        model=None if model is None else model.name,
        failed=failed,
    )
