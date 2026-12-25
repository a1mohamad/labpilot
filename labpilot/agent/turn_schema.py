"""What the agent answers: the places it chose, and each turn it took (D173).

One structured answer, not the provider's own multi-tool calling: our routes may change
the model in the middle of a run, and every provider can give one JSON object.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from labpilot.agent._schema import counted
from labpilot.agent.action import TOOLS, Action
from labpilot.agent.compare_schema import difference_fields, one_difference
from labpilot.agent.errors import TurnError
from labpilot.agent.finding import Finding
from labpilot.agent.guess import GUESS_STATUSES, OPEN, SUPPORTED, Guess
from labpilot.agent.place import Place
from labpilot.agent.work import Works
from labpilot.ingest import SIDES

CHOOSE_TOOL_NAME = "choose_places"
TURN_TOOL_NAME = "take_turn"

MAX_GUESSES = 6
MAX_PLACES = 8
MAX_SEARCHES = 5


@dataclass(frozen=True, slots=True)
class Choice:
    """The first turn: places by their names, guesses, and (side, words) to search."""

    a: tuple[str, ...]
    b: tuple[str, ...]
    guesses: tuple[Guess, ...]
    searches: tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class Turn:
    guesses: tuple[Guess, ...]
    seen: tuple[Finding, ...]
    actions: tuple[Action, ...]
    done: bool


_TEXT = {"type": "string"}
_TEXTS = {"type": "array", "items": _TEXT}


def _object(fields: dict, required: Sequence[str]) -> dict[str, object]:
    return {"type": "object", "properties": fields, "required": list(required)}


def _list(fields: dict, required: Sequence[str]) -> dict[str, object]:
    return {"type": "array", "items": _object(fields, required)}


def choose_schema(sides: Sequence[str]) -> dict[str, object]:
    places = {f"{side.lower()}_places": _TEXTS for side in sides}
    side = {"type": "string", "enum": list(sides)}
    return _object(
        {
            "guesses": _TEXTS,
            **places,
            "searches": _list({"side": side, "words": _TEXT}, ["side", "words"]),
        },
        [*places, "guesses"],
    )


def _strings(value: object, limit: int) -> tuple[str, ...]:
    items = value if isinstance(value, list) else []
    texts = [" ".join(x.split()) for x in items if isinstance(x, str) and x.strip()]
    return tuple(dict.fromkeys(texts))[:limit]


def read_choice(arguments: dict[str, object], *, works: Works) -> Choice:
    """The choice. It is refused when no place of it exists: the names were made up."""
    named = {
        side: _strings(arguments.get(f"{side.lower()}_places"), MAX_PLACES)
        if side in works
        else ()
        for side in SIDES
    }
    real = [work.find(name) for side, work in works.items() for name in named[side]]
    if not any(real):
        raise TurnError("none of the chosen places exists")
    searches = []
    found = arguments.get("searches")
    for item in found if isinstance(found, list) else []:
        if isinstance(item, dict) and item.get("side") in tuple(works):
            words = item.get("words")
            if isinstance(words, str) and words.strip():
                searches.append((item["side"], " ".join(words.split())))
    guesses = _strings(arguments.get("guesses"), MAX_GUESSES)
    return Choice(
        a=named["A"],
        b=named["B"],
        guesses=tuple(Guess(text) for text in guesses),
        searches=tuple(searches[:MAX_SEARCHES]),
    )


def turn_schema(tools: Sequence[str]) -> dict[str, object]:
    status = {"type": "string", "enum": list(GUESS_STATUSES)}
    numbers = {"type": "array", "items": {"type": "integer"}}
    guess = {"text": _TEXT, "why": _TEXT, "findings": numbers, "status": status}
    tool = {"type": "string", "enum": list(tools)}
    action = {"tool": tool, "a": _TEXTS, "b": _TEXTS, "text": _TEXT}
    return _object(
        {
            "guesses": _list(guess, ["text", "why", "status"]),
            "seen": _list(difference_fields(), ["what", "how", "effect"]),
            "actions": _list(action, ["tool"]),
            "done": {"type": "boolean"},
        },
        ["guesses", "actions", "done"],
    )


def read_turn(
    arguments: dict[str, object],
    *,
    works: Works,
    pieces: Mapping[str, Sequence[Place]],
    findings: int,
    limit: int,
) -> Turn:
    """One turn. `findings` is how many findings the notes hold: a guess may only point
    at those (numbers count from 1), and without one it is not "supported"."""
    if not isinstance(arguments.get("guesses"), list):
        raise TurnError("a turn needs a list of guesses")
    seen = [
        one
        for item in _dicts(arguments.get("seen"))
        if (one := one_difference(item, works, pieces, "the agent")) is not None
    ]
    guesses = [_guess(item, findings) for item in _dicts(arguments["guesses"])]
    return Turn(
        guesses=tuple(g for g in guesses if g is not None)[:MAX_GUESSES],
        seen=tuple(seen),
        actions=_actions(arguments.get("actions"), limit),
        done=arguments.get("done") is True,
    )


def _dicts(value: object) -> list[dict]:
    items = value if isinstance(value, list) else []
    return [item for item in items if isinstance(item, dict)]


def _guess(item: dict, findings: int) -> Guess | None:
    text = item.get("text")
    if not isinstance(text, str) or not text.strip():
        return None
    status = item.get("status") if item.get("status") in GUESS_STATUSES else OPEN
    given = item.get("findings")
    numbers = tuple(
        place
        for n in (given if isinstance(given, list) else [])
        if (place := counted(n, findings)) is not None
    )
    if status == SUPPORTED and not numbers:
        status = OPEN  # a guess is supported by a finding, not by a feeling
    why = item.get("why")
    reason = " ".join(why.split()) if isinstance(why, str) else ""
    return Guess(" ".join(text.split()), status, reason, numbers)


def _actions(value: object, limit: int) -> tuple[Action, ...]:
    found: dict[str, Action] = {}
    for item in _dicts(value):
        if item.get("tool") not in TOOLS:
            continue
        text = item.get("text")
        action = Action(
            tool=item["tool"],
            a=_strings(item.get("a"), MAX_PLACES),
            b=_strings(item.get("b"), MAX_PLACES),
            text=" ".join(text.split()) if isinstance(text, str) else "",
        )
        found.setdefault(action.key, action)
    return tuple(found.values())[:limit]
