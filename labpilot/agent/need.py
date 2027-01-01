"""What a question NEEDS (D171): the one owner of the sides and of the wish."""

from dataclasses import dataclass, replace

from labpilot.agent._saved_value import with_tuples
from labpilot.ingest import SIDES, Side

DIFFER = "differ"
BUGS = "bugs"
EXPLAIN = "explain"
CHECK = "check"
RESULTS = "results"
IMPROVE = "improve"
WANTS = (DIFFER, BUGS, EXPLAIN, CHECK, RESULTS, IMPROVE)
# Only these have a complete list that the full check can make (D178).
LISTED = (DIFFER, BUGS, IMPROVE)
# The wishes behind which a difference or a mistake can stand.
PROBLEMS = (DIFFER, BUGS, IMPROVE, RESULTS)


@dataclass(frozen=True, slots=True)
class Need:
    """`files`: read the works at all? `sides`: the works it is about. `everything`:
    the person asked for the COMPLETE list. `saved`: what was found before is enough,
    so nothing new is looked at."""

    files: bool
    sides: tuple[Side, ...]
    wants: str = EXPLAIN
    everything: bool = False
    saved: bool = False

    def __post_init__(self) -> None:
        with_tuples(self)


def present_sides(a: str, b: str) -> tuple[Side, ...]:
    """The sides that have a file."""
    return tuple(side for side, id_ in zip(SIDES, (a, b), strict=True) if id_)


def safe_need(sides: tuple[Side, ...]) -> Need:
    """When nobody could decide: read everything there is, with every tool that fits.

    A wrong "read less" can hide the cause; a wrong "read more" costs some seconds.
    """
    if not sides:
        return Need(files=False, sides=())
    if sides == ("A",):
        return Need(files=True, sides=sides, wants=EXPLAIN)
    return Need(files=True, sides=sides, wants=DIFFER if len(sides) == 2 else BUGS)


def settled(need: Need, sides: tuple[Side, ...]) -> Need:
    """The need, with the rules that no model may break."""
    if not sides or not need.files:
        return Need(files=False, sides=(), wants=need.wants, saved=need.saved)
    about = tuple(side for side in sides if side in need.sides) or sides
    wants = need.wants if need.wants in WANTS else safe_need(about).wants
    # A alone is the reference the person trusts: explained, never checked (D106).
    if about == ("A",) and wants in (BUGS, IMPROVE, DIFFER):
        wants = EXPLAIN
    # One work has nothing to differ from: the question is whether it is right.
    if about == ("B",) and wants == DIFFER:
        wants = BUGS
    everything = need.everything and wants in LISTED
    return replace(need, sides=about, wants=wants, everything=everything)
