import logging
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from typing import Any

from labpilot.agent.cases import Load, case_of
from labpilot.agent.choose_schema import Choice
from labpilot.agent.errors import TurnError
from labpilot.agent.first_round import READ_WHOLE_TOKENS
from labpilot.agent.mode import mode_named
from labpilot.agent.place import Place
from labpilot.agent.state import State
from labpilot.agent.tools import Case
from labpilot.agent.work import Work
from labpilot.ingest import Chunk, Side
from labpilot.timing import in_this_context

logger = logging.getLogger(__name__)

# What the quick model reads of each side when the work does not fit whole: 44 and 43 of
# 68 facts, where 12,000 gave 38 and 36, for 2 seconds more (M132).
SIDE_TOKENS = 30_000
# What a strong model reads of each side: it named 17 of 18 facts with it, and more code
# makes it slower. The functions of a bigger side are put in order, the best one first.
BEST_TOKENS = 12_000
# A chosen file of at most this size is read as it is: about 400 lines. With 2,000 the
# comparison of two scripts of 4,500 and 3,200 tokens read nine fragments, more tokens
# than both files, and not the function with the loss (2026-12-25). SIDE_TOKENS still
# holds, so many files never come whole.
SMALL_FILE_TOKENS = 5_000

# The pieces of each side, the best first. It raises TurnError when nobody can say it.
BestPlaces = Callable[[Case], Mapping[Side, Sequence[Place]]]
Choose = Callable[[State, Case], Choice]
# (the side, the queries, only these files or None) -> its best chunks.
SearchInside = Callable[
    [Work, Sequence[str], Collection[str] | None], tuple[Chunk, ...]
]


def make_choose_node(
    load: Load, best: BestPlaces, choose: Choose, search: SearchInside
) -> Callable[[State], dict[str, Any]]:
    """What is read first of a big work (D172, D174, D221).

    Every function gets a chance (`best`), and the best ones that fit are opened. When
    nobody gives the chances, a normal model names the places and writes the searches;
    code then searches INSIDE the files of those places and widens every hit to its
    whole function. The chosen files are never sent whole.
    """

    def choose_node(state: State) -> dict[str, Any]:
        case = case_of(state, load)
        try:
            ranked = best(case)
        except TurnError as exc:
            logger.warning("no chance for each function, a model chooses: %s", exc)
            return by_a_normal_model(state, case)
        asked = f"{case.question} {state.get('asked', '')}"
        order = {
            side: (*_named(work, asked), *ranked[side])
            for side, work in case.works.items()
        }
        found = [
            place
            for side, work in case.works.items()
            for place in _that_fit(work, order[side], SIDE_TOKENS)[::-1]
        ]
        notes = state["notes"].with_open(found)
        logger.info("best places: %s", [place.label for place in reversed(notes.open)])
        wide = READ_WHOLE_TOKENS // len(case.works)
        wider = tuple(
            place
            for side, work in case.works.items()
            for place in _that_fit(work, order[side], wide)
        )
        must = mode_named(state.get("mode")).must_read
        reach = tuple(
            place
            for side, work in case.works.items()
            for place in _that_fit(work, order[side], must)
        )
        return {"notes": notes, "wider": wider, "reach": reach}

    def by_a_normal_model(state: State, case: Case) -> dict[str, Any]:
        try:
            choice = choose(state, case)
        except TurnError as exc:
            logger.warning("nobody chose places, the search does it: %s", exc)
            choice = Choice((), (), ())
        sides = list(case.works)
        with ThreadPoolExecutor(max(1, len(sides))) as pool:
            look = partial(_look, case, choice, search, state.get("asked", ""))
            looks = list(pool.map(in_this_context(look), sides))
        found = [place for places in looks for place in places]
        notes = state["notes"].with_open(found)
        logger.info("chosen: %s", [place.label for place in notes.open])
        return {"notes": notes, "reach": notes.open}

    return choose_node


def _that_fit(work: Work, places: Iterable[Place], budget: int) -> list[Place]:
    """The first places that fit in `budget`, the best one first. (The open places of
    the notes are kept the other way round: the next steps read the newest first.)"""
    kept: list[Place] = []
    used = 0
    for place in places:
        cost = work.cost(place)
        if used + cost <= budget and not any(k.covers(place) for k in kept):
            kept.append(place)
            used += cost
    return kept


def _named(work: Work, asked: str) -> list[Place]:
    """What the person named: the model once chose the parent classes of PPO and not
    ppo.py. A big file only says WHERE to look: as a place it would swallow the pieces
    in it."""
    return [p for p in work.called_in(asked) if _small(work, p)]


def _small(work: Work, place: Place) -> bool:
    return bool(place.name) or work.cost(place) <= SMALL_FILE_TOKENS


def _look(
    case: Case, choice: Choice, search: SearchInside, asked: str, side: str
) -> tuple[Place, ...]:
    work = case.works[side]
    named = work.find_all(choice.a if side == "A" else choice.b)
    words = [text for of, text in choice.searches if of == side]
    files = {place.source for place in named} or None
    chunks = search(work, [case.question, *words], files)
    # What the model named comes first: it read the map of the whole work.
    opened = [p for p in named if _small(work, p)]
    opened += _named(work, f"{case.question} {asked}")
    found = [work.of_chunk(chunk) for chunk in chunks]
    # A search that finds nothing must not leave the first round without code.
    return (*opened, *found) or named
