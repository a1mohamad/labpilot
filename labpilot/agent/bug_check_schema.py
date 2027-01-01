"""The suspects of a bug check and the verdicts of its judge (D199)."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import replace

from labpilot.agent._schema import counted
from labpilot.agent.errors import BugsError
from labpilot.agent.finding import (
    BUG,
    CHANGES,
    EFFECTS,
    MAY_CHANGE,
    NOT_KNOWN,
    NOTHING,
    PROBABLE,
    PROVEN,
    Finding,
)
from labpilot.agent.place import Place
from labpilot.agent.work import Work

logger = logging.getLogger(__name__)

SUSPECTS_TOOL_NAME = "list_suspects"
VERDICTS_TOOL_NAME = "judge_suspects"
MAX_SUSPECTS = 40

KINDS = ("concept", "method", "numbers", "code", "logic")
REAL, MINOR, INTENDED = "real", "minor", "intended"
FALSE, UNCLEAR = "false", "unclear"
# How the doubt of a judge begins, behind the effect of a finding.
ON_PURPOSE = "One check says that this may be on purpose:"
VERDICTS = (REAL, MINOR, INTENDED, FALSE, UNCLEAR)


def suspects_schema() -> dict[str, object]:
    text = {"type": "string"}
    fields = {
        "kind": {"type": "string", "enum": list(KINDS)},
        "piece": {"type": "integer", "description": "the number of the piece"},
        "line": {**text, "description": "one line, copied letter by letter"},
        "what": {**text, "description": "what is wrong, in one or two sentences"},
        "how": {**text, "description": "what it changes in the result"},
        "effect": {"type": "string", "enum": list(EFFECTS)},
    }
    item = {
        "type": "object",
        "properties": fields,
        "required": ["kind", "line", "what", "how", "effect"],
    }
    return {
        "type": "object",
        "properties": {"suspects": {"type": "array", "items": item}},
        "required": ["suspects"],
    }


def _text(item: dict, key: str) -> str:
    value = item.get(key)
    return " ".join(value.split()) if isinstance(value, str) else ""


def read_suspects(
    arguments: dict[str, object], *, work: Work, pieces: Sequence[Place], found_by: str
) -> tuple[Finding, ...]:
    """The suspects whose line really stands in the work. None is a good answer."""
    items = arguments.get("suspects")
    if not isinstance(items, list):
        raise BugsError("there is no list of suspects")
    if len(items) > MAX_SUSPECTS:
        raise BugsError(f"{len(items)} suspects from one call")
    found = []
    for item in items:
        if not isinstance(item, dict):
            continue
        line, what = item.get("line"), _text(item, "what")
        if not isinstance(line, str) or not line.strip() or not what:
            continue
        near = list(pieces)
        piece = counted(item.get("piece"), len(near))
        if piece is not None:
            near.insert(0, near[piece])
        proof = work.proof(line, near)
        if proof is None:
            continue
        effect = item.get("effect") if item.get("effect") in EFFECTS else MAY_CHANGE
        suspect = Finding(
            kind=BUG,
            what=what,
            effect=effect,
            how=_text(item, "how"),
            sure=NOT_KNOWN,
            found_by=found_by,
            **{work.side.lower(): proof},
        )
        found.append(suspect)
    if items and not found:
        raise BugsError("no suspect quotes a line that is in the work")
    return tuple(found)


def verdicts_schema() -> dict[str, object]:
    text = {"type": "string"}
    item = {
        "type": "object",
        "properties": {
            "n": {"type": "integer"},
            # Before the verdict on purpose: two judges agreed on a "bug" that one
            # small calculation disproves (2026-12-25).
            "example": {
                **text,
                "description": "a tiny input, what the code gives, what is right",
            },
            "reason": text,
            "verdict": {"type": "string", "enum": list(VERDICTS)},
            "how": text,
        },
        "required": ["n", "example", "reason", "verdict"],
    }
    return {
        "type": "object",
        "properties": {"verdicts": {"type": "array", "items": item}},
        "required": ["verdicts"],
    }


# One vote about one suspect: (verdict, reason, how it changes the result).
Vote = tuple[str, str, str]


def read_verdicts(arguments: dict[str, object], count: int) -> dict[int, Vote]:
    """The votes by the place of the suspect (0, 1, ...). No vote at all is an error,
    because a judge that says nothing must not look like a judge that agrees."""
    given = arguments.get("verdicts")
    listed = given if isinstance(given, list) else []
    items = [item for item in listed if isinstance(item, dict)]
    votes: dict[int, Vote] = {}
    for position, item in enumerate(items):
        verdict, place = item.get("verdict"), counted(item.get("n"), count)
        if place is None and "n" not in item and len(items) == count:
            place = position  # one for each suspect, only the numbers were left out
        if place is not None and verdict in VERDICTS:
            votes[place] = (verdict, _text(item, "reason"), _text(item, "how"))
    if count and not votes:
        raise BugsError("the judge gave no verdict")
    return votes


def judged(suspect: Finding, votes: Sequence[Vote | None]) -> Finding | None:
    """The suspect after its votes, or None: a suspect is never shown as a bug (D199).

    Every judge says real: proven. Some say real and none says false: probable. A
    judge that calls it "on purpose" leaves its reason as a doubt: this is an opinion
    about the wish of the author, and the code still does it. Minor everywhere: it
    stays, as a thing that changes nothing. Everything else is dropped, also a suspect
    that no judge looked at.
    """
    given = [vote for vote in votes if vote is not None]
    all_voted = len(given) == len(votes)
    said = {verdict for verdict, _, _ in given}
    if REAL in said and FALSE not in said:
        how = next((h for v, _, h in given if v == REAL and h), suspect.how)
        effect = MAY_CHANGE if suspect.effect == NOTHING else suspect.effect
        everybody = said == {REAL} and all_voted
        if not everybody and effect == CHANGES:
            effect = MAY_CHANGE
        # One voice alone proves nothing: in the loop the second reader speaks later.
        sure = PROVEN if everybody and len(votes) > 1 else PROBABLE
        if doubt := next((why for v, why, _ in given if v == INTENDED), ""):
            how = f"{how} ({ON_PURPOSE} {doubt.strip()})".strip()
        return replace(suspect, how=how, effect=effect, sure=sure)
    if said == {MINOR}:
        sure = PROVEN if all_voted and len(votes) > 1 else PROBABLE
        return replace(suspect, effect=NOTHING, sure=sure)
    return None
