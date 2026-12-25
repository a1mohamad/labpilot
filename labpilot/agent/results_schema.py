"""The numbers that the works report: read by a model, checked and calculated by code
(D181)."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import product

from labpilot.agent.errors import ResultsError
from labpilot.agent.finding import MAY_CHANGE, PROVEN, RESULT, Finding, Proof
from labpilot.agent.place import Place
from labpilot.agent.work import Works

RESULTS_TOOL_NAME = "list_numbers"
MAX_NUMBERS = 40
# How many calculated lines go into the notes: every turn and the answer read them.
MAX_SUMS = 12

TRAIN, VALIDATION, TEST = "training", "validation", "test"
NOT_STATED = "not stated"
DATA = (TRAIN, VALIDATION, TEST, "other", NOT_STATED)


@dataclass(frozen=True, slots=True)
class Number:
    """One reported number. `way` is how it was measured, in the words of the work."""

    side: str
    metric: str
    value: float
    written: str
    data: str
    way: str
    quote: str
    place: Place


# A number as people write it: 0.8226, 1,234.5, 1e-3.
_NUMBER = r"-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][+-]?\d+)?"
# What may not stand behind it: then the model gave only a part of the number.
_GOES_ON = r"(?!\d|\.\d|,\d{3}(?!\d)|[eE][+-]?\d)"


def results_schema(sides: Sequence[str]) -> dict[str, object]:
    text = {"type": "string"}
    fields = {
        "side": {"type": "string", "enum": list(sides)},
        "line": {**text, "description": "the line, copied letter by letter"},
        "metric": {**text, "description": "the metric in one or two words: F1"},
        "value": {**text, "description": "the number as it is written: 0.8226"},
        "data": {"type": "string", "enum": list(DATA)},
        "way": {**text, "description": "how it was measured, if the text says it"},
    }
    item = {
        "type": "object",
        "properties": fields,
        "required": ["side", "line", "metric", "value", "data"],
    }
    return {
        "type": "object",
        "properties": {"numbers": {"type": "array", "items": item}},
        "required": ["numbers"],
    }


def read_numbers(arguments: dict[str, object], *, works: Works) -> tuple[Number, ...]:
    """The numbers whose line is in the work and whose value is in that line."""
    items = arguments.get("numbers")
    if not isinstance(items, list):
        raise ResultsError("there is no list of numbers")
    found = [n for item in items[:MAX_NUMBERS] if (n := _number(item, works))]
    if items and not found:
        raise ResultsError("no number stands in a line of the works")
    unique = {(n.side, _word(n.metric), n.written, n.data): n for n in found}
    return tuple(unique.values())


def _number(item: object, works: Works) -> Number | None:
    if not isinstance(item, dict) or item.get("side") not in tuple(works):
        return None
    fields = {key: item.get(key) for key in ("line", "metric", "value")}
    if not all(isinstance(value, str) and value.strip() for value in fields.values()):
        return None
    line, metric, written = (value.strip() for value in fields.values())
    digits = re.search(_NUMBER, written)
    if digits is None:
        return None
    # The whole number must stand in the line: "0.82" is not in "0.8226".
    held = re.search(rf"(?<![\d.,]){re.escape(digits[0])}{_GOES_ON}(\s*%)?", line)
    if held is None:
        return None
    if held[1] and "%" not in written:
        written += "%"
    place = works[item["side"]].reported(line)
    if place is None:
        return None
    way = item.get("way")
    return Number(
        side=item["side"],
        metric=metric,
        value=float(digits[0].replace(",", "")),
        written=written,
        data=item.get("data") if item.get("data") in DATA else NOT_STATED,
        way=" ".join(way.split()) if isinstance(way, str) else "",
        quote=" ".join(line.split()),
        place=place,
    )


def _word(metric: str) -> str:
    return re.sub(r"[^a-z0-9]", "", metric.lower())


def as_findings(numbers: Sequence[Number]) -> tuple[Finding, ...]:
    found = []
    for n in numbers:
        way = f", {n.way}" if n.way else ""
        proof = Proof(n.place, n.quote)
        found.append(
            Finding(
                RESULT,
                f"{n.side}: {n.metric} = {n.written} on {n.data} data{way}",
                MAY_CHANGE,
                sure=PROVEN,
                found_by="the reported numbers",
                **{n.side.lower(): proof},
            )
        )
    return tuple(found)


def _other_scale(one: Number, two: Number) -> bool:
    """Is one of them a percent and the other a share (82.3 and 0.823)? Their difference
    means nothing."""
    if ("%" in one.written) != ("%" in two.written):
        return True
    small, big = sorted((abs(one.value), abs(two.value)))
    return 0 < small <= 1 < big <= 100 and 50 <= big / small <= 200


def calculated(numbers: Sequence[Number]) -> tuple[str, ...]:
    """What code may calculate, in at most MAX_SUMS sentences, what can be compared
    first.

    Inside one work: training against validation or test. Between A and B: only the
    same metric on the same kind of data, and the sentence says what else must be equal.
    Everything else is named as not comparable, so nobody subtracts it.
    """
    lines, refused = [], []
    for one, two in product(numbers, numbers):
        if _word(one.metric) != _word(two.metric):
            continue
        scale = _other_scale(one, two)
        gap = f"{abs(one.value - two.value):.4g}"
        if one.side == two.side:
            if one.data == TRAIN and two.data in (VALIDATION, TEST) and not scale:
                lines.append(
                    f"{one.side}, {one.metric}: {one.data} {one.written} against "
                    f"{two.data} {two.written}, a gap of {gap}"
                )
        elif one.side == "A":
            pair = (
                f"{one.metric}: A {one.written} ({one.data}) against B {two.written} "
                f"({two.data}): "
            )
            if one.data != two.data or one.data == NOT_STATED:
                refused.append(f"{pair}NOT comparable, not the same kind of data")
            elif scale:
                refused.append(f"{pair}NOT comparable, one may be a percent")
            else:
                lines.append(
                    f"{pair}the difference is {gap}, if the data and the way of "
                    "measuring are the same"
                )
    unique = tuple(dict.fromkeys([*lines, *refused]))
    if len(unique) <= MAX_SUMS:
        return unique
    return (*unique[:MAX_SUMS], f"{len(unique) - MAX_SUMS} more pairs are not shown")
