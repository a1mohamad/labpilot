"""The FIRST ROUND: the check that always runs before the agent may stop (D179).

A free loop on a weak model looked at the file names and stopped (M41). So code starts
the main check of the question itself, and the loop may only add to it. The round must
RUN; it does not have to find something (D199).
"""

from collections.abc import Sequence

from labpilot.agent.action import ANALYZE, BUG_CHECK, COMPARE, READ, Action
from labpilot.agent.need import BUGS, CHECK, DIFFER, EXPLAIN, IMPROVE, RESULTS, Need
from labpilot.agent.place import Place
from labpilot.agent.work import Works

# Up to here the works of a question are read whole, in one call. It is today's prompt
# budget (33,200) without the instructions around the code.
WHOLE_TOKENS = 30_000


def fits_whole(works: Works) -> bool:
    return sum(work.tokens for work in works.values()) <= WHOLE_TOKENS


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


def first_actions(need: Need, places: Sequence[Place]) -> tuple[Action, ...]:
    return tuple(Action(tool, places=tuple(places)) for tool in main_checks(need))


def reads_all(need: Need, works: Works) -> bool:
    """A fact or an explanation in a small work: the answer reads all of it itself, and
    there is nothing left for the agent to look for."""
    return main_checks(need) == (READ,) and fits_whole(works)


def wants_a_cause(need: Need) -> bool:
    """Does the answer need guesses that the notes support?"""
    return need.wants in (DIFFER, BUGS, IMPROVE)
