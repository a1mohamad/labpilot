"""What every tool of the agent shares: what it gets, and what it gives back."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from labpilot.agent._saved_value import with_tuples
from labpilot.agent.action import Action
from labpilot.agent.finding import Finding
from labpilot.agent.need import PROBLEMS
from labpilot.agent.place import Place
from labpilot.agent.work import Works


@dataclass(frozen=True, slots=True)
class Case:
    """The question a tool works for. `question` is the clear one, `asked` the person's
    own words, and `works` holds only the sides that it is about."""

    question: str
    works: Works
    wants: str = ""
    summaries: Mapping[str, str] = field(default_factory=dict)
    asked: str = ""

    @property
    def brief(self) -> str:
        """The question for everybody who plans, reads or answers. The rewrite keeps one
        wish and may lose a word that decides, so the own words stand beside it."""
        own = " ".join(self.asked.split())
        if not own or own in " ".join(self.question.split()):
            return self.question
        return f"{self.question}\n(In the person's own words: {own})"

    @property
    def looks_for_problems(self) -> bool:
        """Do the readers look for differences and mistakes? Never in a reference alone,
        and not for an explanation (D106)."""
        return "B" in self.works and self.wants in PROBLEMS


@dataclass(frozen=True, slots=True)
class Look:
    """What one action gave.

    `line` goes into the notes: what was done and what came back, "nothing" too.
    `places` are opened for the reader that asked. `read` are the places that a model
    read for it. `failed` means that the tool did not work
    (no model answered): it is never the same as "nothing found".
    """

    line: str
    places: tuple[Place, ...] = ()
    findings: tuple[Finding, ...] = ()
    failed: bool = False
    read: tuple[Place, ...] = ()

    def __post_init__(self) -> None:
        with_tuples(self)


class Tool(Protocol):
    @property
    def name(self) -> str: ...

    def run(self, action: Action, case: Case) -> Look: ...
