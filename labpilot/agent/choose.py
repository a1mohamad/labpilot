import logging
from collections.abc import Callable, Collection, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from functools import partial
from typing import Any

from labpilot.agent.cases import Load, case_of
from labpilot.agent.errors import TurnError
from labpilot.agent.place import Place
from labpilot.agent.state import State
from labpilot.agent.tools import Case
from labpilot.agent.turn_schema import Choice
from labpilot.agent.work import Work
from labpilot.ingest import Chunk
from labpilot.timing import in_this_context

logger = logging.getLogger(__name__)

# A chosen file of at most this size is read as it is: about 400 lines. With 2,000 the
# comparison of two scripts of 4,500 and 3,200 tokens read nine fragments, more tokens
# than both files, and not the function with the loss (2026-12-25). The limit of a side
# (SIDE_TOKENS in api/tools/compare.py) still holds, so many files never come whole.
SMALL_FILE_TOKENS = 5_000

Choose = Callable[[State, Case], Choice]
# (the side, the queries, only these files or None) -> its best chunks.
SearchInside = Callable[
    [Work, Sequence[str], Collection[str] | None], tuple[Chunk, ...]
]


def make_choose_node(
    load: Load, choose: Choose, search: SearchInside
) -> Callable[[State], dict[str, Any]]:
    """The agent's first turn on a big work (D172, D174).

    The model names the places and writes the searches; code then searches INSIDE the
    files of those places and widens every hit to its whole function. The chosen files
    are never sent whole.
    """

    def choose_node(state: State) -> dict[str, Any]:
        case = case_of(state, load)
        try:
            choice = choose(state, case)
        except TurnError as exc:
            logger.warning("nobody chose places, the search does it: %s", exc)
            choice = Choice((), (), (), ())
        sides = list(case.works)
        with ThreadPoolExecutor(max(1, len(sides))) as pool:
            look = partial(_look, case, choice, search, state.get("asked", ""))
            looks = list(pool.map(in_this_context(look), sides))
        found = [place for places in looks for place in places]
        notes = replace(state["notes"], guesses=choice.guesses).with_open(found)
        logger.info("chosen: %s", [place.label for place in notes.open])
        return {"notes": notes}

    return choose_node


def _look(
    case: Case, choice: Choice, search: SearchInside, asked: str, side: str
) -> tuple[Place, ...]:
    work = case.works[side]
    named = work.find_all(choice.a if side == "A" else choice.b)
    words = [text for of, text in choice.searches if of == side]
    files = {place.source for place in named} or None
    chunks = search(work, [case.question, *words], files)
    # What the model named comes first: it read the map of the whole work. Then what the
    # person named: the model once chose the parent classes of PPO and not ppo.py. A big
    # file only says WHERE to search: as a place it would swallow the pieces in it.
    wanted = (*named, *work.called_in(f"{case.question} {asked}"))
    opened = [p for p in wanted if p.name or work.cost(p) <= SMALL_FILE_TOKENS]
    found = [work.of_chunk(chunk) for chunk in chunks]
    # A search that finds nothing must not leave the first round without code.
    return (*opened, *found) or named
