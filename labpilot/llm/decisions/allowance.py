"""What a decision model may use of a free allowance that lasts a DAY or a MONTH.

Google counts by the minute (walk.py), and its 10,000 calls a day for each key are far
away. Two others are small, and other parts of the app live from the same ones:

- Cloudflare gives 10,000 "neurons" a day, also for its writers and its embedder;
- Netlify gives 300 credits a month, also for Jev as a reranker.

So the decision models take only their share. What they used is counted OUTSIDE the
program (`Ledger`): a restart would forget a month. The app gives a ledger on its
database; without one the count lives as long as the program.
"""

from __future__ import annotations

import datetime
import threading
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from labpilot.llm.decisions.client import DecisionModel


class Ledger(Protocol):
    def add(self, pool: str, period: str, amount: float) -> float:
        """Add `amount` and give the new total; an amount of 0 only reads."""


@dataclass
class InMemory:
    totals: dict[tuple[str, str], float] = field(default_factory=dict)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def add(self, pool: str, period: str, amount: float) -> float:
        with self.lock:
            key = pool, period
            self.totals[key] = self.totals.get(key, 0.0) + amount
            return self.totals[key]


@dataclass(frozen=True, slots=True)
class Allowance:
    """`share`: what the decision models may take of `most`; the rest is the reserve
    for the other parts of the app. `price`: of a million tokens of a model."""

    pool: str
    period: str  # "%Y-%m-%d" for a day, "%Y-%m" for a month (UTC)
    most: float
    share: float
    price: Mapping[str, float]
    price_of_others: float

    def cost(self, model: str, tokens: int) -> float:
        return self.price.get(model, self.price_of_others) * tokens / 1_000_000


# The prices were read on 2026-12-26: $0.24 and $0.038 for a million tokens at
# Cloudflare, with $0.011 for 1,000 neurons; $0.042 at Jev, with $1 for 180 credits.
# How much Netlify takes for the call itself is not known, so Jev counts a third more.
ALLOWANCES = {
    "CLOUDFLARE": Allowance(
        pool="cloudflare neurons",
        period="%Y-%m-%d",
        most=10_000,
        share=0.4,
        price={"@cf/cloudflare/clef-flash": 3_455},
        price_of_others=21_818,
    ),
    "NETLIFY": Allowance(
        pool="netlify credits",
        period="%Y-%m",
        most=300,
        share=0.5,
        price={},
        price_of_others=10,
    ),
}
# The longest text each model reads. clef cuts a longer one without an error, and then
# it answers about a text that it did not see (its page, 2026-12-26).
CONTEXT = {
    "gemini-decision-2": 262_144,
    "gemini-decision-1": 262_144,
    "@cf/cloudflare/clef-2": 65_536,
    "@cf/cloudflare/clef": 65_536,
    "@cf/cloudflare/clef-flash": 24_576,
}

_ledger: Ledger = InMemory()


def use_ledger(ledger: Ledger) -> None:
    global _ledger
    _ledger = ledger


def _period(allowance: Allowance) -> str:
    return datetime.datetime.now(datetime.UTC).strftime(allowance.period)


def why_not(model: DecisionModel, tokens: int) -> str | None:
    """Why this model is not asked now, or None."""
    if tokens > CONTEXT.get(model.model, tokens):
        return f"the text is too long for it ({tokens} tokens)"
    allowance = ALLOWANCES.get(model.provider)
    if allowance is None:
        return None
    used = _ledger.add(allowance.pool, _period(allowance), 0.0)
    if used + allowance.cost(model.model, tokens) > allowance.most * allowance.share:
        return f"our share of the free {allowance.pool} is used up"
    return None


def spend(model: DecisionModel, tokens: int) -> None:
    """Count one call that was sent, also when it failed: it may have been counted."""
    allowance = ALLOWANCES.get(model.provider)
    if allowance is not None:
        cost = allowance.cost(model.model, tokens)
        _ledger.add(allowance.pool, _period(allowance), cost)
