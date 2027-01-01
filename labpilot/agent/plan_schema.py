"""What the investigator answers in its own turn: what explains the question, what is
still missing, and the next jobs."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from labpilot.agent._schema import counted, list_of, object_of, one_line, rows, texts
from labpilot.agent.errors import TurnError
from labpilot.agent.job import Job
from labpilot.agent.notes import Chain
from labpilot.agent.place import Place
from labpilot.agent.work import Works

PLAN_TOOL_NAME = "plan_next"
MOST_CHAINS = 6
MOST_PLACES = 6

_TEXT = {"type": "string"}


@dataclass(frozen=True, slots=True)
class Plan:
    """`missing`: what the person asked and nothing in the notebook answers yet, in one
    sentence, or "". `not_here`: a file or a part that the question is about and that no
    work has; code has looked for it. `repeated`: how many planned jobs were left out,
    because the same way was followed before."""

    chains: tuple[Chain, ...] = ()
    missing: str = ""
    not_here: str = ""
    jobs: tuple[Job, ...] = ()
    repeated: int = 0


def plan_schema(*, last: bool) -> dict[str, object]:
    """In the last turn nobody can work on a job any more, so none is asked for."""
    numbers = {"type": "array", "items": {"type": "integer"}}
    explains = {
        "findings": {**numbers, "description": "their numbers in the notebook"},
        "chain": {**_TEXT, "description": "this line, so this happens, so ..."},
    }
    job = {
        "title": _TEXT,
        "job": {**_TEXT, "description": "what to follow, from where to where"},
        "begin": {"type": "array", "items": _TEXT, "description": "path::Name"},
    }
    fields = {
        "explains": list_of(explains, ["findings", "chain"]),
        "missing": {**_TEXT, "description": "what is still without an answer, or ''"},
        "not_here": {
            **_TEXT,
            "description": "the name of what the question is about, if no work has it",
        },
    }
    if last:
        return object_of(fields, ["explains", "missing", "not_here"])
    fields["jobs"] = list_of(job, ["title", "job", "begin"])
    return object_of(fields, ["explains", "missing", "not_here", "jobs"])


def read_plan(
    arguments: dict[str, object],
    *,
    works: Works,
    findings: int,
    most: int,
) -> Plan:
    """`findings`: how many the notebook holds; a chain may only name those. `most`: how
    many jobs there is room for."""
    if not isinstance(arguments.get("explains"), list):
        raise TurnError("a plan says what explains the question, or an empty list")
    if most and not isinstance(arguments.get("jobs"), list):
        raise TurnError("a plan needs a list of jobs, it may be empty")
    chains = []
    for item in rows(arguments["explains"]):
        given = item.get("findings")
        held = [counted(n, findings) for n in given] if isinstance(given, list) else []
        numbers = tuple(dict.fromkeys(n for n in held if n is not None))
        # A chain without a finding is an opinion, and no part of an answer.
        if numbers and (text := one_line(item.get("chain"))):
            chains.append(Chain(text, numbers))
    jobs = []
    for item in rows(arguments.get("jobs")) if most else ():
        text = one_line(item.get("job"))
        if text:
            title = one_line(item.get("title")) or text[:60]
            names = texts(item.get("begin"), MOST_PLACES)
            jobs.append(Job(title, text, places_named(names, works)))
    return Plan(
        chains=tuple(chains[:MOST_CHAINS]),
        missing=one_line(arguments.get("missing")),
        not_here=_absent(one_line(arguments.get("not_here")), works),
        jobs=tuple(jobs[:most]),
    )


def _absent(name: str, works: Works) -> str:
    """The name, when really no work has a place or a file with it."""
    empty = name.strip(" .'\"").lower() in ("", "none", "nothing", "n/a")
    return "" if empty or any(work.find(name) for work in works.values()) else name


def places_named(names: Sequence[str], works: Works) -> tuple[Place, ...]:
    """The places that a model means by "B train.py::fit" or "train.py::fit". Without a
    side it is the first work that has it. A name that nobody has is left out: a job may
    begin without one."""
    found = []
    for name in names:
        side = name[:1] if name[1:2] in (" ", ":") and name[:1] in works else ""
        asked = [works[side]] if side else list(works.values())
        place = next((p for work in asked if (p := work.find(name)) is not None), None)
        if place is not None:
            found.append(place)
    return tuple(dict.fromkeys(found))
