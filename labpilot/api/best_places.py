"""Which code of a big work is read first? A decision model scores every function.

A normal model chose places from a map of names, and it took 5 to 17 seconds. This reads
the first lines of every function, takes about 3 seconds, and opened the code behind 219
of 252 facts of the answer keys where the old way opened 186 (M110).

A work with many functions is asked in two steps (D245): first its files, by their paths
and the names in them, then the functions of the best files.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence

from labpilot.agent import BEST_TOKENS, BestPlaces, Case, Place, TurnError, Work
from labpilot.api.tool_calls import at_once
from labpilot.ingest import Side
from labpilot.llm import AllFreeTiersExhausted, decide_with, models_for, yes_no
from labpilot.prompts import (
    MUST_READ,
    MUST_READ_FILE,
    best_files_text,
    best_places_text,
)

logger = logging.getLogger(__name__)

# What one call reads: about 8,000 tokens, and a key has 50,000 a minute.
ASKED_A_CALL = 60
PIECE_CHARS = 300
CALLS_AT_ONCE = 8
PLACES_SECONDS = 10.0
# So many functions of a side get a chance: about 40,000 tokens. Of a side with more of
# them the files are asked first. Every key line of 22 big sides stood in a file that
# was kept (M127).
MOST_PIECES = 300
# One file may hold more functions than that; above this the normal model chooses.
MOST_IN_ONE_FILE = 1_500


def make_best_places() -> BestPlaces:
    def best_places(case: Case) -> Mapping[Side, tuple[Place, ...]]:
        # A side that every reader reads whole needs no order.
        big = {s: w for s, w in case.works.items() if w.tokens > BEST_TOKENS}
        held = at_once(lambda work: _within_reach(case.question, work), [*big.values()])
        pieces = dict(zip(big, held, strict=True))
        jobs = [
            (side, some) for side, places in pieces.items() for some in _groups(places)
        ]
        chances = at_once(
            lambda job: _piece_chances(case.question, big[job[0]], job[1]),
            jobs,
            CALLS_AT_ONCE,
        )
        scored: dict[Side, list[tuple[float, Place]]] = {side: [] for side in pieces}
        for (side, some), chance in zip(jobs, chances, strict=True):
            if chance is None:
                chance = _chances_of_their_files(case.question, big[side], some)
            scored[side] += zip(chance, some, strict=True)
        # Equal chances keep the order of the files.
        order = {
            side: tuple(place for _, place in sorted(held, key=lambda one: -one[0]))
            for side, held in scored.items()
        }
        return {
            side: order.get(side, work.whole()) for side, work in case.works.items()
        }

    return best_places


def _groups(asked: Sequence) -> list[Sequence]:
    starts = range(0, len(asked), ASKED_A_CALL)
    return [asked[start : start + ASKED_A_CALL] for start in starts]


def _within_reach(question: str, work: Work) -> tuple[Place, ...]:
    """The functions that get a chance: all of them, or the ones of the best files."""
    pieces = work.pieces()
    if len(pieces) <= MOST_PIECES:
        return pieces
    inside: dict[str, list[Place]] = {}
    for piece in pieces:
        inside.setdefault(piece.source, []).append(piece)
    chance = _file_chances(question, work, list(inside))
    kept: list[Place] = []
    for source in sorted(inside, key=lambda name: -chance[name]):
        # A file that has no room is passed over; a smaller one behind it may fit.
        if not kept or len(kept) + len(inside[source]) <= MOST_PIECES:
            kept += inside[source]
    if len(kept) > MOST_IN_ONE_FILE:
        raise TurnError(f"{len(kept)} functions in one file are too many to score")
    logger.info("%s: %d of %d functions", work.side, len(kept), len(pieces))
    return tuple(kept)


def _chances_of_their_files(
    question: str, work: Work, places: Sequence[Place]
) -> tuple[float, ...]:
    """What stands in for the chances of a group that got no answer. One silent call may
    not throw away the answers of all the others."""
    chance = _file_chances(question, work, list({p.source: None for p in places}))
    return tuple(chance[place.source] for place in places)


def _file_chances(
    question: str, work: Work, sources: Sequence[str]
) -> dict[str, float]:
    def ask(some: Sequence[str]) -> tuple[float, ...] | None:
        named = [(s, [p.name for p in work.units_in(s) if p.name]) for s in some]
        return _chances(best_files_text(question, named), MUST_READ_FILE, len(some))

    groups = _groups(sources)
    chances = at_once(ask, groups, CALLS_AT_ONCE)
    if any(chance is None for chance in chances):
        raise TurnError("no decision model scored the files")
    return {
        source: value
        for some, chance in zip(groups, chances, strict=True)
        for source, value in zip(some, chance or (), strict=True)
    }


def _piece_chances(
    question: str, work: Work, places: Sequence[Place]
) -> tuple[float, ...] | None:
    shown = [
        (place.name_for_a_model, work.text(place)[:PIECE_CHARS]) for place in places
    ]
    return _chances(best_places_text(question, shown), MUST_READ, len(places))


def _chances(text: str, wording: str, count: int) -> tuple[float, ...] | None:
    """A chance for each of `count` things in `text`, or None when nobody answered."""
    try:
        got = decide_with(
            # One model for all: the chances of two cannot be put in one order.
            models_for("places")[:1],
            text,
            {str(n): yes_no(wording.format(n=n)) for n in range(count)},
            total_seconds=PLACES_SECONDS,
        )
    except AllFreeTiersExhausted:
        return None
    return tuple(float(got.answers[str(n)].value) for n in range(count))
