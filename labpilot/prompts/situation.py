"""Which works are there: the same words for everybody who plans, leads or reads."""

from collections.abc import Sequence

_SITUATION = {
    "AB": "It is about two works: A is the reference, B is the person's own work.",
    "A": "It is about one work: A, a reference that the person trusts. It is "
    "explained; never look for mistakes in it.",
    "B": "It is about one work: B, the person's own work. There is no reference.",
}


def situation_of(sides: Sequence[str]) -> str:
    return _SITUATION["".join(sorted(sides))]
