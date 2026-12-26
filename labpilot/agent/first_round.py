"""The FIRST ROUND: the check that always runs before the agent may stop (D179).

A free loop on a weak model looked at the file names and stopped (M41). So code starts
the main check of the question itself, and the loop may only add to it. The round must
RUN; it does not have to find something (D199).
"""

from collections.abc import Sequence

from labpilot.agent.action import ANALYZE, BUG_CHECK, COMPARE, READ, Action
from labpilot.agent.need import BUGS, CHECK, EXPLAIN, RESULTS, Need
from labpilot.agent.place import Place
from labpilot.agent.work import Works

# Up to here the works of a question are read whole, in one call. It is today's prompt
# budget (33,200) without the instructions around the code.
WHOLE_TOKENS = 30_000


# One comparison of a changed copy reads about this much of both sides, and one question
# makes at most this many of them. A model lists four or five differences a call, no
# matter how much it reads: nine changed files gave 6 findings in one comparison and 11
# in four, for the same number of tokens (2026-12-25).
COPY_GROUP_TOKENS = 9_000
COPY_GROUPS = 4


# For a fact or an explanation no check runs: the answer alone reads the code. Two such
# questions about works of 44,000 and 78,000 tokens took 136 and 124 seconds with the
# agent's turns, and 21 and 15 in one call that read everything, with the same facts
# (start version, one run). A longer text was not tried often enough.
READ_WHOLE_TOKENS = 60_000


def _tokens(works: Works) -> int:
    return sum(work.tokens for work in works.values())


def fits_whole(works: Works) -> bool:
    return _tokens(works) <= WHOLE_TOKENS


def main_checks(need: Need) -> tuple[str, ...]:
    """The table of D179. Two checks run at the same time.

    "Is my version correct?" on two works needs both: the comparison shows what B does
    otherwise, and the bug check shows what is wrong in B although A never says it.
    """
    if need.wants == RESULTS:
        return (ANALYZE,)
    if need.wants in (EXPLAIN, CHECK):
        return (READ,)
    if len(need.sides) == 2:
        return (COMPARE, BUG_CHECK) if need.wants == BUGS else (COMPARE,)
    # One work of the person. A alone never comes here with such a wish (D106).
    return (BUG_CHECK,)


def first_actions(
    need: Need, places: Sequence[Place], works: Works, *, copied: bool = False
) -> tuple[Action, ...]:
    """The checks of the first round. A copy with many changes is compared in groups."""
    actions = []
    for tool in main_checks(need):
        if tool == COMPARE and copied:
            groups = copy_groups(places, works)
            actions += [Action(COMPARE, places=group) for group in groups]
        else:
            actions.append(Action(tool, places=tuple(places)))
    return tuple(actions)


def by_file(places: Sequence[Place]) -> list[list[Place]]:
    """The changed places of a copy, the ones of one file and its twin together: code
    lists them file by file, the two sides of a change beside each other."""
    pairs: list[list[Place]] = [[]]
    for place in places:
        files = {(held.side, held.source) for held in pairs[-1]}
        both = {side for side, _ in files} == {"A", "B"}
        if both and (place.side, place.source) not in files:
            pairs.append([])  # the next file: the changes of one file stay together
        pairs[-1].append(place)
    return pairs


def copy_groups(places: Sequence[Place], works: Works) -> list[tuple[Place, ...]]:
    """The changed places of a copy in groups of about the same size, a file and its
    twin always together."""
    pairs = by_file(places)
    total = sum(works[place.side].cost(place) for place in places)
    limit = max(COPY_GROUP_TOKENS, total // COPY_GROUPS)
    groups: list[list[Place]] = [[]]
    used = 0
    for pair in pairs:
        cost = sum(works[place.side].cost(place) for place in pair)
        whole_pair = {place.side for place in pair} == {"A", "B"}
        full = used + cost > limit and whole_pair and len(groups) < COPY_GROUPS
        if full and {held.side for held in groups[-1]} == {"A", "B"}:
            groups.append([])
            used = 0
        groups[-1] += pair
        used += cost
    return [tuple(group) for group in groups]


def reads_all(need: Need, works: Works) -> bool:
    """A fact or an explanation in a work of this size: the answer reads all of it
    itself, and there is nothing left for the agent to look for."""
    return main_checks(need) == (READ,) and _tokens(works) <= READ_WHOLE_TOKENS
