"""Places become the parts of a prompt, under a token budget (D174)."""

from __future__ import annotations

from collections.abc import Sequence

from labpilot.agent import Place, Work, Works
from labpilot.prompts import Part
from labpilot.retrieval import link_line


def part_of(work: Work, place: Place, *, links: bool = True) -> Part:
    shown = tuple(link_line(link) for link in work.links(place)) if links else ()
    return Part(place.label, work.text(place), shown)


def within(
    works: Works, places: Sequence[Place], budget: int
) -> tuple[tuple[Place, ...], tuple[Place, ...]]:
    """(what fits, the places that are not shown whole).

    The places that fit come first, in their order. A place that is too big (a model
    named a whole notebook) is then opened from the inside: its functions or cells,
    while there is room. Dropping it left a comparison with nothing to compare.
    """
    kept: list[Place] = []
    big: list[Place] = []
    used = 0

    def takes(place: Place) -> bool:
        nonlocal used
        cost = works[place.side].cost(place)
        if used + cost > budget:
            return False
        kept.append(place)
        used += cost
        return True

    for place in places:
        if not takes(place):
            big.append(place)
    for place in big:
        for part in works[place.side].inside(place):
            if not any(held.covers(part) or part.covers(held) for held in kept):
                takes(part)
    return tuple(kept), tuple(big)


def not_read(left: Sequence[Place]) -> str:
    """The end of the line of a check that did not read everything it was given."""
    if not left:
        return ""
    names = ", ".join(place.name_for_a_model for place in left[:3])
    more = f" and {len(left) - 3} more" if len(left) > 3 else ""
    return f"; not read whole, too big: {names}{more} (name a function to read it)"
