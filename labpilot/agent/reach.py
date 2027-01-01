"""What must be READ before the loop may end, and what nobody has read yet.

Three states of a part of the code: not read, read, in this prompt. Before, only the
last one was known, so nobody could say what an investigation had never looked at.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from labpilot.agent.place import Place
from labpilot.agent.work import Works

# About how big one part is that a job for unread code gets.
PART_TOKENS = 12_000


def is_read(place: Place, read: Iterable[Place]) -> bool:
    return any(held.covers(place) for held in read)


def unread(reach: Sequence[Place], read: Sequence[Place]) -> tuple[Place, ...]:
    """The places of `reach` that stood in front of no reader, in their order."""
    return tuple(place for place in reach if not is_read(place, read))


def next_unread(
    reach: Sequence[Place], read: Sequence[Place], works: Works
) -> tuple[Place, ...]:
    """As much unread code as one job can take, the best first."""
    taken: list[Place] = []
    used = 0
    for place in unread(reach, read):
        cost = works[place.side].cost(place)
        if taken and used + cost > PART_TOKENS:
            break
        taken.append(place)
        used += cost
    return tuple(taken)
