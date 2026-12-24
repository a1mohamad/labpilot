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
    """(the places that fit, in their order, the ones left out). A place that does not
    fit is skipped and a smaller one after it may still fit."""
    kept: list[Place] = []
    left: list[Place] = []
    used = 0
    for place in places:
        cost = works[place.side].cost(place)
        if used + cost <= budget:
            kept.append(place)
            used += cost
        else:
            left.append(place)
    return tuple(kept), tuple(left)
