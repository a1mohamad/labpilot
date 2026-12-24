"""The list of the decision models: one LINE of decision_models.jsonl for each.

The weekly job (scripts/routing/decision_check.py) asks each one small questions whose
answers we know, and proposes changes to that file in its pull request. The words are
those of the chat models: "trusted", "not trusted" (it fails sometimes) and "dead" (its
provider refuses it). Deleting a line is always safe, and the job remembers it.

"trusted" says only that it works. How GOOD it is on our tasks is measured in the
redesign (D182).
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

from labpilot.llm.decisions.client import DecisionModel

FILE = Path(__file__).with_name("decision_models.jsonl")
TRUSTED, NOT_TRUSTED, DEAD = "trusted", "not trusted", "dead"


@dataclass(frozen=True, slots=True)
class Known:
    """One line of the file."""

    provider: str
    model: str
    state: str
    seconds: float  # of one small call, the median of the last test
    why: str  # with the day

    @property
    def decision_model(self) -> DecisionModel:
        return DecisionModel(self.provider, self.model)

    @property
    def name(self) -> str:
        return self.decision_model.name


def read(text: str) -> tuple[Known, ...]:
    """The lines of the file. A broken line is an error that names the line."""
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            known = Known(**json.loads(line))
            if known.state not in (TRUSTED, NOT_TRUSTED, DEAD):
                raise ValueError(f"{known.state!r} is not a state")
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{FILE.name}, line {number}: {exc}") from exc
        found.append(known)
    return tuple(found)


def load(path: Path = FILE) -> tuple[Known, ...]:
    return read(path.read_text(encoding="utf-8")) if path.exists() else ()


def as_text(known: Iterable[Known]) -> str:
    return "".join(json.dumps(asdict(k), ensure_ascii=True) + "\n" for k in known)


DECISION_MODELS = load()


def working(known: Iterable[Known] = DECISION_MODELS) -> tuple[DecisionModel, ...]:
    """The models to ask, the trusted ones first. No dead one."""
    order = [k for state in (TRUSTED, NOT_TRUSTED) for k in known if k.state == state]
    return tuple(k.decision_model for k in order)
