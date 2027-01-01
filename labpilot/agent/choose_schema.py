"""The places that a normal model chooses when no decision model scores them (D172)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from labpilot.agent._schema import list_of, object_of, one_line, rows, texts
from labpilot.agent.errors import TurnError
from labpilot.agent.work import Works
from labpilot.ingest import SIDES

CHOOSE_TOOL_NAME = "choose_places"
MAX_PLACES = 8
MAX_SEARCHES = 5


@dataclass(frozen=True, slots=True)
class Choice:
    """Places by their names, and (side, words) to search."""

    a: tuple[str, ...]
    b: tuple[str, ...]
    searches: tuple[tuple[str, str], ...]


def choose_schema(sides: Sequence[str]) -> dict[str, object]:
    """The guesses are asked for and not read: writing them first is a part of the
    measured prompt. The jobs come from the investigator, after the first look."""
    text = {"type": "string"}
    many = {"type": "array", "items": text}
    places = {f"{side.lower()}_places": many for side in sides}
    side = {"type": "string", "enum": list(sides)}
    searches = list_of({"side": side, "words": text}, ["side", "words"])
    fields = {"guesses": many, **places, "searches": searches}
    return object_of(fields, [*places, "guesses"])


def read_choice(arguments: dict[str, object], *, works: Works) -> Choice:
    """The choice. It is refused when no place of it exists: the names were made up."""
    named = {
        side: texts(arguments.get(f"{side.lower()}_places"), MAX_PLACES)
        if side in works
        else ()
        for side in SIDES
    }
    real = [work.find(name) for side, work in works.items() for name in named[side]]
    if not any(real):
        raise TurnError("none of the chosen places exists")
    searches = [
        (item["side"], words)
        for item in rows(arguments.get("searches"))
        if item.get("side") in tuple(works) and (words := one_line(item.get("words")))
    ]
    return Choice(named["A"], named["B"], tuple(searches[:MAX_SEARCHES]))
