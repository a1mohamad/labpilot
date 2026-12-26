"""The list of differences that a compare call gives, read into findings with proofs."""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence

from labpilot.agent._schema import counted
from labpilot.agent.errors import DifferencesError
from labpilot.agent.finding import (
    DIFFERENCE,
    EFFECTS,
    MAY_CHANGE,
    PROBABLE,
    PROVEN,
    Finding,
    Proof,
)
from labpilot.agent.place import Place
from labpilot.agent.work import Works
from labpilot.ingest import SIDES
from labpilot.retrieval import file_with

logger = logging.getLogger(__name__)

COMPARE_TOOL_NAME = "list_differences"
# More than this from ONE call is a runaway.
MAX_DIFFERENCES = 60


def difference_fields() -> dict[str, object]:
    """One difference (or one thing the agent saw). The lines come first on purpose:
    the proof before the judgment (D199)."""

    def text(meaning: str) -> dict[str, object]:
        return {"type": "string", "description": meaning}

    def number(meaning: str) -> dict[str, object]:
        return {"type": "integer", "description": meaning}

    return {
        "a_piece": number("the number of the piece of A: 2 for [A2]"),
        "a_line": text("one line of A, copied letter by letter"),
        "b_piece": number("the number of the piece of B"),
        "b_line": text("one line of B, copied letter by letter"),
        "what": text("what is different, in one sentence"),
        "how": text("how it changes the result, in one sentence"),
        "effect": {"type": "string", "enum": list(EFFECTS)},
        "missing_in": {
            "type": "string",
            "enum": ["none", *SIDES],
            "description": "the side that never does it",
        },
        "look_for": text("the name to search in the side that lacks it"),
    }


def compare_schema() -> dict[str, object]:
    item = {
        "type": "object",
        "properties": difference_fields(),
        "required": ["what", "how", "effect"],
    }
    return {
        "type": "object",
        "properties": {"differences": {"type": "array", "items": item}},
        "required": ["differences"],
    }


def read_differences(
    arguments: dict[str, object],
    *,
    works: Works,
    pieces: Mapping[str, Sequence[Place]],
    found_by: str,
) -> tuple[Finding, ...]:
    """The differences whose lines really stand in the works. An empty list is a good
    answer. A list in which EVERY line is made up is not: the next model is asked."""
    items = arguments.get("differences")
    if not isinstance(items, list):
        raise DifferencesError("there is no list of differences")
    if len(items) > MAX_DIFFERENCES:
        raise DifferencesError(f"{len(items)} differences from one call")
    found = [
        one
        for item in items
        if isinstance(item, dict)
        and (one := one_difference(item, works, pieces, found_by)) is not None
    ]
    if items and not found:
        raise DifferencesError("no difference quotes a line that is in the works")
    if len(found) < len(items):
        logger.warning(
            "%d of %d differences dropped: no real line",
            len(items) - len(found),
            len(items),
        )
    return tuple(found)


def _text(item: dict, key: str) -> str:
    value = item.get(key)
    return " ".join(value.split()) if isinstance(value, str) else ""


def one_difference(
    item: dict, works: Works, pieces: Mapping[str, Sequence[Place]], found_by: str
) -> Finding | None:
    """The finding, or None when no line of it stands in the works."""
    what = _text(item, "what")
    proofs = {side: _proof(item, side, works, pieces) for side in SIDES}
    if not what or not any(proofs.values()):
        return None
    missing = item.get("missing_in") if item.get("missing_in") in SIDES else ""
    if missing and proofs[missing] is not None:
        missing = ""  # it quotes the side that should not have it
    how, sure = _text(item, "how"), PROVEN
    if missing:
        there = _still_there(works, missing, _text(item, "look_for"))
        if there is None:
            sure = PROBABLE  # nobody could check the whole side
        elif there:
            sure, how = PROBABLE, f"{how} (but {missing} has it in {there})".strip()
    for side, proof in proofs.items():
        if proof is not None and (other := works[side].replaced(proof)):
            # The line is real, but it is not the value in use everywhere.
            sure, how = PROBABLE, f"{how} (but in {side}, {other})".strip()
    effect = item.get("effect") if item.get("effect") in EFFECTS else MAY_CHANGE
    return Finding(
        kind=DIFFERENCE,
        what=what,
        effect=effect,
        how=how,
        a=proofs["A"],
        b=proofs["B"],
        missing=missing,
        sure=sure,
        found_by=found_by,
    )


def _proof(
    item: dict, side: str, works: Works, pieces: Mapping[str, Sequence[Place]]
) -> Proof | None:
    line, work = item.get(f"{side.lower()}_line"), works.get(side)
    if work is None or not isinstance(line, str) or not line.strip():
        return None
    shown = list(pieces.get(side, ()))
    piece = counted(item.get(f"{side.lower()}_piece"), len(shown))
    if piece is not None:
        shown.insert(0, shown[piece])
    return work.proof(line, shown)


def _still_there(works: Works, missing: str, wanted: str) -> str | None:
    """Is `wanted` in the side that is said to lack it? The file that has it, "" when it
    is nowhere, None when a search can show nothing: no words, a side with missing
    lines, or words that the side which DOES it does not have either."""
    lacks, does = works.get(missing), works.get("B" if missing == "A" else "A")
    if lacks is None or lacks.lines_missing or len(wanted) < 3:
        return None
    if there := file_with(lacks.files, wanted):
        return there
    return "" if does is not None and file_with(does.files, wanted) else None
