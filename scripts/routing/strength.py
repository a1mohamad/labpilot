"""How strong is a new model, 1 to 5? Four rules, the first that knows it wins (D196).

1. We know its family (names.py): the strength of the family.
2. Artificial Analysis has measured it (scores.py).
3. The most similar model of the same line: the nearest OLDER version. A Flash never
   gets the strength of a Pro; when only a bigger model is known, one step less. An
   older version never makes a new model too weak: then it is 3, "guess".
4. Nothing similar: 3, and the word "guess".
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from scripts.routing.names import (
    clean,
    dotted,
    family_of_id,
    known_ids,
    strength_of_family,
    without_date,
)
from scripts.routing.scores import SOURCE, Scores

GUESS = 3
WEAKEST = 3  # below this a new model is not added


@dataclass(frozen=True, slots=True)
class Strength:
    value: int
    confidence: str
    source: str  # for the person who reads the table
    family: str


# The words for the size of a model, small to big. A model without such a word is the
# normal one of its line ("GLM-5.4" beside "GLM-5.4 Flash").
SIZES = {
    "nano": 1,
    "tiny": 1,
    "mini": 2,
    "lite": 2,
    "small": 3,
    "flash": 3,
    "medium": 4,
    "pro": 5,
    "plus": 5,
    "large": 5,
    "max": 5,
    "ultra": 5,
}
NORMAL = 4
# They say how a model is served or trained, not which one it is.
NOISE = re.compile(r"instruct|it|chat|preview|exp|fast|fp\d+|a\d+b|\d+e|v")


@dataclass(frozen=True, slots=True)
class Parts:
    line: tuple[str, ...]  # what stands before the version: ("kimi", "k")
    version: tuple[int, ...]
    size: tuple[str, ...]
    billions: float | None
    others: frozenset[str]  # "code", "vl": another kind of model

    @property
    def rank(self) -> int:
        return min((SIZES[s] for s in self.size), default=NORMAL)


def parts(model_id: str) -> Parts:
    """ "kimi-k3.2-flash" -> line kimi k, version 3.2, size flash."""
    line, size, others = [], [], set()
    version: tuple[int, ...] = ()
    billions = None
    just_version = False
    for word in without_date(clean(model_id)).split("-"):
        number = re.fullmatch(r"([a-z]*?)v?(\d+(?:\.\d+)*)", word)
        big = re.fullmatch(r"(\d+(?:\.\d+)?)b", word)
        after_version, just_version = just_version, False
        if big:
            billions = float(big[1])
        elif number and not version:
            version = tuple(int(n) for n in number[2].split("."))
            line += [number[1]] if number[1] else []
            just_version = True
        elif after_version and re.fullmatch(r"\d", word):
            version = (*version, int(word))  # "mistral-medium-3-5"
        elif word in SIZES:
            size.append(word)
        elif NOISE.fullmatch(word):
            continue
        elif version:
            others.add(word)
        else:
            line.append(word)
    return Parts(tuple(line), version, tuple(size), billions, frozenset(others))


def _same_size(a: Parts, b: Parts) -> bool:
    if a.size or b.size:
        return a.size == b.size
    if a.billions is None or b.billions is None:
        return a.billions == b.billions
    return max(a.billions, b.billions) <= 1.25 * min(a.billions, b.billions)


def _is_bigger(a: Parts, b: Parts) -> bool:
    """Is `a` a bigger model than `b`? No when it cannot be said."""
    if not (a.size or b.size) and (a.billions or b.billions):
        return bool(a.billions and b.billions and a.billions > 1.25 * b.billions)
    return a.rank > b.rank


def _at_least_a_guess(
    value: int, source: str, old: Parts, new: Parts, family: str
) -> tuple[int, str]:
    """A weak OLD version does not prove that the new one is weak. Measured 2026-12-24
    on the models we know, each hidden once: without this, MiniMax M3.1 Flash (5) and
    Qwen3.8 27B (4) were "too weak" and nobody would have tested them."""
    if value < GUESS and old.version < new.version:
        return GUESS, f"guess: newer than {family}"
    return value, source


def similar(
    model_id: str, corrected: Mapping[str, int] | None = None
) -> tuple[int, str] | None:
    """(strength, where it comes from) of the nearest relative that we know."""
    new = parts(model_id)
    relatives = []
    for known_id, family in known_ids():
        old = parts(known_id)
        if old.line == new.line and old.others == new.others:
            value = strength_of_family(family, corrected)[0]
            relatives.append((old, value, family))
    same = [r for r in relatives if _same_size(r[0], new)]
    older = [r for r in same if r[0].version <= new.version]
    if older:
        old, value, family = max(older, key=lambda r: r[0].version)
        return _at_least_a_guess(value, f"like {family}", old, new, family)
    bigger = [
        r for r in relatives if _is_bigger(r[0], new) and r[0].version <= new.version
    ]
    if bigger:
        old, value, family = max(bigger, key=lambda r: (r[0].version, -r[0].rank))
        source = f"one step under {family}, which is bigger"
        return _at_least_a_guess(max(1, value - 1), source, old, new, family)
    if same:  # only newer ones: it is not better than they are
        _, value, family = min(same, key=lambda r: r[0].version)
        return max(1, min(GUESS, value - 1)), f"older than {family}"
    return None


def strength_of(
    model_id: str,
    *,
    effort: str = "high",
    scores: Scores | None = None,
    corrected: Mapping[str, int] | None = None,
) -> Strength:
    """`corrected`: the strengths of families that Artificial Analysis corrected."""
    family = family_of_id(model_id)
    if family:
        value, confidence = strength_of_family(family, corrected)
        return Strength(value, confidence, "we know this model", family)
    # Two ids of one unknown model ("-cheap", another date) share a family name.
    family = dotted(without_date(clean(model_id)))
    value = scores.strength_of(model_id, effort) if scores else None
    if value is not None:
        return Strength(value, "medium", SOURCE, family)
    found = similar(model_id, corrected)
    if found:
        return Strength(found[0], "low", found[1], family)
    return Strength(GUESS, "low", "guess: nothing similar is known", family)
