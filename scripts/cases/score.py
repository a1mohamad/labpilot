"""Make one honest number out of the answers to many questions.

As in HealthBench (OpenAI, 2025): an answer key is a list of rules, each rule asks one
thing and is judged alone with yes or no, a rule can cost points, and the points are
divided by the most that could be reached. So a question gets 1 at best, and less than
0 when the answer claims something false and says nothing right.

Cases of one `family` share their code or their subject, so a family counts ONCE: ten
cases of one project may not be ten times as important as one case of another. Chat
questions get their own number, because an easy chat answer would hide a bad
comparison, and one number for each right reaction ("chat: ask"), because an assistant
that always asks back would look careful.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from statistics import mean

from scripts.cases.cases import CHAT, Case


def rules(case: Case, question: str) -> list[tuple[int, str]]:
    """(points, rule) for a judge. +1 must be there, 0 is true and may be there, -1
    must not be there. That each rule weighs the same is our choice, not measured."""
    answer = case.key["answers"][question]
    what = {item["id"]: item["what"] for item in case.key["items"]}
    never = answer.get("never")
    return [
        *((1, what[item]) for item in answer.get("main", ())),
        *((1, sentence) for sentence in answer.get("say", ())),
        *((0, what[item]) for item in answer.get("also", ())),
        *([(-1, never)] if never else []),
    ]


def question_points(judged: Iterable[tuple[int, bool]]) -> float:
    """`judged` holds (points, is it in the answer?) for every rule of a question."""
    judged = list(judged)
    best = sum(points for points, _ in judged if points > 0)
    return sum(points for points, there in judged if there) / best


def case_points(case: Case, points: Mapping[str, float]) -> float | None:
    """The mean of the questions of this case that were asked, or None."""
    asked = [points[q["id"]] for q in case.about["questions"] if q["id"] in points]
    return mean(asked) if asked else None


def score(cases: Iterable[Case], points: Mapping[str, float]) -> dict[str, float]:
    """{"works": ..., "chat": ..., "only B": ...}: the two scores, then each kind.
    A group without an asked question is not in the result. The cases that we wrote
    ourselves (`handmade`) never count (D214)."""
    families: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for case in cases:
        got = case_points(case, points)
        if got is None or case.is_handmade:
            continue
        kind, family = case.about["kind"], case.about["family"]
        families[kind][family].append(got)
        if kind != CHAT:
            families["works"][family].append(got)
            continue
        for question in case.about["questions"]:
            if question["id"] in points:
                reaction = f"{CHAT}: {question['right']}"
                families[reaction][family].append(points[question["id"]])
    return {
        name: max(0.0, mean(mean(numbers) for numbers in group.values()))
        for name, group in families.items()
    }
