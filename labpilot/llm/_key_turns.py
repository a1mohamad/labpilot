"""The Google keys share the work: each call of a model starts at the next key.

In a fixed order the first key does everything until its minute or its day is full: of
70 calls key 1 answered 11, key 2 answered 53, key 3 answered 6 and three keys none
(2026-12-26). A second process does not see that minute, so it meets the refusal. The
decision models take turns in the same way (decisions/walk.py).
"""

from __future__ import annotations

import itertools
import threading
from collections.abc import Sequence
from typing import TypeVar

from labpilot.llm.registry import GOOGLE_KEYS

Tier = TypeVar("Tier")

_lock = threading.Lock()
_turns: dict[str, int] = {}


def share_keys(chain: Sequence[Tier]) -> tuple[Tier, ...]:
    """The chain, in which a Google model that stands there with several keys begins at
    the next one. Only neighbours of ONE model change places: the order of the models is
    measured, and an account of another provider is never touched."""
    shared: list[Tier] = []
    for model, tiers in itertools.groupby(chain, key=_google_model):
        held = list(tiers)
        if model is not None and len(held) > 1:
            first = _next_turn(model) % len(held)
            held = [*held[first:], *held[:first]]
        shared += held
    return tuple(shared)


def _google_model(tier: object) -> str | None:
    if getattr(tier, "api_key_env", None) not in GOOGLE_KEYS:
        return None
    return getattr(tier, "model", None)


def _next_turn(model: str) -> int:
    with _lock:
        turn = _turns.get(model, 0)
        _turns[model] = turn + 1
    return turn


def _forget() -> None:
    """Tests only: every test starts at the first key."""
    with _lock:
        _turns.clear()
