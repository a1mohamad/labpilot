"""What every tool of the agent shares: what it gets, and what it gives back."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from labpilot.agent.action import Action
from labpilot.agent.finding import Finding
from labpilot.agent.place import Place
from labpilot.agent.work import Works


@dataclass(frozen=True, slots=True)
class Case:
    """The question a tool works for. `question` is the clear one."""

    question: str
    works: Works
    wants: str = ""


@dataclass(frozen=True, slots=True)
class Look:
    """What one action gave.

    `line` goes into the notes: what was done and what came back, "nothing" too.
    `places` are opened for the next turn. `failed` means that the tool did not work
    (no model answered): it is never the same as "nothing found".
    """

    line: str
    places: tuple[Place, ...] = ()
    findings: tuple[Finding, ...] = ()
    failed: bool = False


class Tool(Protocol):
    @property
    def name(self) -> str: ...

    def run(self, action: Action, case: Case) -> Look: ...
