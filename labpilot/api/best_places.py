"""Which code of a big work is read first? A decision model scores every function.

A normal model chose places from a map of names, and it took 5 to 17 seconds. This reads
the first lines of every function, takes about 3 seconds, and opened the code behind 219
of 252 facts of the answer keys where the old way opened 186 (M110).
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence

from labpilot.agent import SIDE_TOKENS, BestPlaces, Case, Place, TurnError, Work
from labpilot.api.tool_calls import at_once
from labpilot.ingest import Side
from labpilot.llm import AllFreeTiersExhausted, DecisionModel, decide_with, yes_no
from labpilot.prompts import MUST_READ, best_places_text

logger = logging.getLogger(__name__)

# One model for all pieces: the chances of two models cannot be put in one order.
PLACES_MODEL = (DecisionModel("GOOGLE", "gemini-decision-2"),)
# What one call reads: about 8,000 tokens, and a key has 50,000 a minute.
PIECES_A_CALL = 60
PIECE_CHARS = 300
CALLS_AT_ONCE = 8
PLACES_SECONDS = 10.0
# About 200,000 tokens, more than half of what six keys have in a minute. A bigger work
# is left to the normal model, which reads only the names.
MOST_PIECES = 1_500


def make_best_places() -> BestPlaces:
    def best_places(case: Case) -> Mapping[Side, tuple[Place, ...]]:
        # A side that is read whole needs no choice.
        big = {s: w for s, w in case.works.items() if w.tokens > SIDE_TOKENS}
        pieces = {side: work.pieces() for side, work in big.items()}
        total = sum(map(len, pieces.values()))
        if total > MOST_PIECES:
            raise TurnError(f"{total} pieces are too many for a decision model")
        jobs = [
            (side, held[start : start + PIECES_A_CALL])
            for side, held in pieces.items()
            for start in range(0, len(held), PIECES_A_CALL)
        ]
        chances = at_once(
            lambda job: _chances(case.question, case.works[job[0]], job[1]),
            jobs,
            CALLS_AT_ONCE,
        )
        if any(chance is None for chance in chances):
            raise TurnError("no decision model scored the pieces")
        scored: dict[Side, list[tuple[float, Place]]] = {side: [] for side in pieces}
        for (side, some), chance in zip(jobs, chances, strict=True):
            scored[side] += zip(chance or (), some, strict=True)
        # Equal chances keep the order of the files.
        order = {
            side: tuple(place for _, place in sorted(held, key=lambda one: -one[0]))
            for side, held in scored.items()
        }
        return {
            side: order.get(side, work.whole()) for side, work in case.works.items()
        }

    return best_places


def _chances(
    question: str, work: Work, places: Sequence[Place]
) -> tuple[float, ...] | None:
    shown = [
        (place.name_for_a_model, work.text(place)[:PIECE_CHARS]) for place in places
    ]
    asked = {str(n): yes_no(MUST_READ.format(n=n)) for n in range(len(places))}
    try:
        got = decide_with(
            PLACES_MODEL,
            best_places_text(question, shown),
            asked,
            total_seconds=PLACES_SECONDS,
        )
    except AllFreeTiersExhausted:
        return None
    return tuple(float(got.answers[str(n)].value) for n in range(len(places)))
