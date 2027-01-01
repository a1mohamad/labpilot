"""Which code stands in front of a reader (docs page 45)?

A work that fits is shown whole: a part of the code alone named fewer facts than all of
it (14 against 17 of 21). Of a bigger one the reader gets, in this order: what it asked
for, where the job begins, what these parts use, what a search by the words of the job
finds, and then the best code for the question.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Sequence

from labpilot.agent import Case, Job, Place, State, Work
from labpilot.api.tools.showing import within
from labpilot.ingest import Chunk, Side

# Both sides together. Flash-Lite named 8, 13, 14 and 11 of 36 facts with 30,000,
# 60,000, 90,000 and 130,000 tokens (M128).
JOB_TOKENS = 60_000

SearchInside = Callable[
    [Work, Sequence[str], Collection[str] | None], tuple[Chunk, ...]
]


def fits_a_reader(case: Case) -> bool:
    return sum(work.tokens for work in case.works.values()) <= JOB_TOKENS


def code_for(
    state: State, case: Case, job: Job, search: SearchInside
) -> dict[Side, tuple[Place, ...]]:
    """The places for this job, by side, what matters most first."""
    asked = tuple(reversed(job.asked))
    if fits_a_reader(case):
        return {side: work.whole() for side, work in case.works.items()}
    share = JOB_TOKENS // len(case.works)
    best = (*state.get("wider", ()), *reversed(state["notes"].open))
    shown = {}
    for side, work in case.works.items():
        mine = [p for p in (*asked, *job.places) if p.side == side]
        if work.tokens <= share:
            shown[side] = work.whole()
            continue
        hits = search(work, [f"{job.title}. {job.text}"], None)
        found = [work.of_chunk(chunk) for chunk in hits]
        rest = [p for p in (*state["reach"], *best) if p.side == side]
        wanted = (*mine, *work.behind(mine), *found, *rest)
        shown[side] = within(case.works, _once(wanted), share)[0]
    return shown


def _once(places: Sequence[Place]) -> tuple[Place, ...]:
    """Each place once, in its order. A whole file that is wanted late may not push out
    the function that is wanted first."""
    kept: list[Place] = []
    for place in places:
        if not any(held.covers(place) for held in kept):
            kept.append(place)
    return tuple(kept)
