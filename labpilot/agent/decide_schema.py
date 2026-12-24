"""The answer of the normal model that decides when no decision model can (D182)."""

from collections.abc import Sequence

from labpilot.agent.errors import DecideError
from labpilot.agent.need import WANTS, Need

DECIDE_TOOL_NAME = "decide_need"
ABOUT = ("AB", "A", "B")


def decide_schema(sides: Sequence[str]) -> dict[str, object]:
    two = {"about": {"type": "string", "enum": list(ABOUT)}} if len(sides) == 2 else {}
    fields = {
        "files": {"type": "boolean"},
        **two,
        "wants": {"type": "string", "enum": list(WANTS)},
        "everything": {"type": "boolean"},
    }
    return {"type": "object", "properties": fields, "required": list(fields)}


def read_need(arguments: dict[str, object], sides: Sequence[str]) -> Need:
    wants, about = arguments.get("wants"), arguments.get("about", "".join(sides))
    if wants not in WANTS:
        raise DecideError(f"'wants' must be one of {WANTS}, got {wants!r}")
    if about not in ABOUT:
        raise DecideError(f"'about' must be one of {ABOUT}, got {about!r}")
    return Need(
        files=arguments.get("files") is not False,
        sides=tuple(side for side in sides if side in about),
        wants=wants,
        everything=arguments.get("everything") is True,
    )
