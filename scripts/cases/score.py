"""Make one honest number out of the points of many questions.

`points` holds a number from 0 to 1 for each question. Cases of one `family` share
their code or their subject, so a family counts ONCE: ten cases of one project may not
be ten times as important as one case of another. Chat questions get their own number,
because an easy chat answer would hide a bad comparison.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from statistics import mean

from scripts.cases.cases import CHAT, Case


def case_points(case: Case, points: Mapping[str, float]) -> float | None:
    """The mean of the questions of this case that were asked, or None."""
    asked = [points[q["id"]] for q in case.about["questions"] if q["id"] in points]
    return mean(asked) if asked else None


def score(cases: Iterable[Case], points: Mapping[str, float]) -> dict[str, float]:
    """{"works": ..., "chat": ..., "only B": ...}: the two scores, then each kind.
    A group without an asked question is not in the result."""
    families: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for case in cases:
        got = case_points(case, points)
        if got is None:
            continue
        kind, family = case.about["kind"], case.about["family"]
        families[kind][family].append(got)
        if kind != CHAT:
            families["works"][family].append(got)
    return {
        name: mean(mean(numbers) for numbers in group.values())
        for name, group in families.items()
    }
