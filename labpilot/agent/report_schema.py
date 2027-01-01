"""What a READER reports about its job: what it found, which steps are right, and which
code it must see (docs page 45).

Every line that it copies is looked up in the works. A step without a real line is no
step, and a finding without one is no finding.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from labpilot.agent._saved_value import with_tuples
from labpilot.agent._schema import list_of, object_of, one_line, rows
from labpilot.agent.action import LINKS, READ, SEARCH, TEXT_SEARCH, Action
from labpilot.agent.compare_schema import difference_fields, one_difference
from labpilot.agent.errors import TurnError
from labpilot.agent.finding import BUG, NOT_KNOWN, NOTHING, Finding
from labpilot.agent.job import Fine
from labpilot.agent.place import Place
from labpilot.agent.work import Works

REPORT_TOOL_NAME = "report"
MOST_FINDINGS = 10
MOST_FINE = 8
MOST_NEEDS = 4
# What some models write into the list to say that it is empty.
NO_FINDING = ("none", "nothing", "n/a", "no difference", "no finding")
# The tools that a reader may ask for. Each has one job (F4).
NEED_TOOLS = (READ, LINKS, TEXT_SEARCH, SEARCH)

_TEXT = {"type": "string"}


@dataclass(frozen=True, slots=True)
class Report:
    """`read`: the places that stood in front of the reader."""

    findings: tuple[Finding, ...] = ()
    fine: tuple[Fine, ...] = ()
    needs: tuple[Action, ...] = ()
    read: tuple[Place, ...] = ()

    def __post_init__(self) -> None:
        with_tuples(self)


def report_schema(sides: Sequence[str], *, finds: bool) -> dict[str, object]:
    """`finds`: does the question look for differences or mistakes? In a reference
    alone, and in an explanation, nobody looks for them (D106)."""
    side = {"type": "string", "enum": list(sides)}
    step = {
        "side": side,
        "line": {**_TEXT, "description": "one line, copied letter by letter"},
        "step": {**_TEXT, "description": "what it does, in one sentence"},
    }
    need = {
        "tool": {"type": "string", "enum": list(NEED_TOOLS)},
        "side": side,
        "name": {**_TEXT, "description": "the name or the words for the tool"},
    }
    fields: dict[str, object] = {}
    if finds:
        keep = {"A", "B"} - {*sides}
        held = {
            name: field
            for name, field in difference_fields().items()
            if not any(name.startswith(f"{one.lower()}_") for one in keep)
            and (len(sides) == 2 or name not in ("missing_in", "look_for"))
        }
        lines = [f"{one.lower()}_line" for one in sides]
        fields["findings"] = list_of(held, [*lines, "what", "how", "effect"])
    fields["fine"] = list_of(step, ["side", "line", "step"])
    fields["need"] = list_of(need, ["tool", "side", "name"])
    return object_of(fields, list(fields))


def read_report(
    arguments: dict[str, object],
    *,
    works: Works,
    pieces: Mapping[str, Sequence[Place]],
    finds: bool,
    found_by: str,
) -> Report:
    """The report. It is refused when it is empty, and when no line of it is real: a
    turn brings a finding, a step that is right, or the name of what is missing."""
    given = rows(arguments.get("findings")) if finds else []
    found = [
        _suspect(one)
        for item in given
        if (one := one_difference(item, works, pieces, found_by)) is not None
        and one.effect != NOTHING
        # A line of the reference alone shows nothing about the work of the person.
        and (one.b is not None or one.missing)
        and one.what.strip(" .").lower() not in NO_FINDING
    ]
    fine = []
    for item in rows(arguments.get("fine")):
        step, side = one_line(item.get("step")), item.get("side")
        line, work = item.get("line"), works.get(side) if side in works else None
        if work is None or not step or not isinstance(line, str):
            continue
        proof = work.proof(line, pieces.get(side, ()))
        if proof is not None:
            fine.append(Fine(step, proof))
    needs = _needs(arguments.get("need"), works)
    if not (found or fine or needs):
        raise TurnError("the report has no line that stands in the works")
    return Report(
        findings=tuple(found[:MOST_FINDINGS]), fine=tuple(fine[:MOST_FINE]), needs=needs
    )


def _suspect(finding: Finding) -> Finding:
    """A difference has a line of both sides, or a side that never does it. Everything
    else is a mistake of one work on its own: a suspect until a judge has read it."""
    if finding.missing or (finding.a is not None and finding.b is not None):
        return finding
    return replace(finding, kind=BUG, sure=NOT_KNOWN)


def _needs(value: object, works: Works) -> tuple[Action, ...]:
    found: dict[str, Action] = {}
    for item in rows(value):
        tool, side = item.get("tool"), item.get("side")
        name = one_line(item.get("name"))
        if tool not in NEED_TOOLS or side not in works or not name:
            continue
        if tool in (READ, LINKS):
            action = Action(tool, **{side.lower(): (name,)})
        else:
            # The place only says which side is meant.
            action = Action(tool, **{side.lower(): (".",)}, text=name)
        found.setdefault(action.key, action)
    return tuple(found.values())[:MOST_NEEDS]
