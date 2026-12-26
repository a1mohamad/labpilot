"""WHO answers which small question: the one routing of the decision models (D233).

Every line of decision_jobs.jsonl is one model on one job. The lines of a job stand in
the order in which its models are asked. A line holds:

- `cutoffs`: from which chance an answer counts. A cutoff belongs to ONE model and ONE
  wording, so it stands beside both, and never as a number in the code of the step.
- `wording`: the number of the words in `prompts/`. A test compares the two.
- `right` of `tested`: how good the model was, and on how many examples. Null and 0: its
  answers were only read by hand, so there is no number.

A model that the weekly job marked as dead is not asked. The weekly job measures the
jobs again and proposes a new order in its pull request (D220).
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass
from pathlib import Path

from labpilot.llm.decisions.client import DecisionModel
from labpilot.llm.decisions.models import DEAD, DECISION_MODELS, Known

FILE = Path(__file__).with_name("decision_jobs.jsonl")


@dataclass(frozen=True, slots=True)
class Seat:
    """One line of the file: a model on a job."""

    job: str
    provider: str
    model: str
    wording: int
    cutoffs: Mapping[str, float]
    right: float | None  # the share of right answers
    tested: int
    day: str

    @property
    def decision_model(self) -> DecisionModel:
        return DecisionModel(self.provider, self.model)


def read(text: str) -> tuple[Seat, ...]:
    """The lines of the file. A broken line is an error that names the line."""
    seats = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            seat = Seat(**json.loads(line))
            chances = [seat.right or 0.0, *seat.cutoffs.values()]
            if not all(0.0 <= chance <= 1.0 for chance in chances):
                raise ValueError("a chance lies between 0 and 1")
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{FILE.name}, line {number}: {exc}") from exc
        seats.append(seat)
    return tuple(seats)


def load(path: Path = FILE) -> tuple[Seat, ...]:
    return read(path.read_text(encoding="utf-8"))


def as_text(seats: Iterable[Seat]) -> str:
    return "".join(json.dumps(asdict(s), ensure_ascii=True) + "\n" for s in seats)


SEATS = load()


def seats_of(
    job: str, seats: Iterable[Seat] = SEATS, known: Iterable[Known] = DECISION_MODELS
) -> tuple[Seat, ...]:
    """The models of a job in their order, without the dead ones. An unknown job is a
    mistake in our code; a job whose models are all dead goes to its normal model."""
    mine = [seat for seat in seats if seat.job == job]
    if not mine:
        raise KeyError(f"there is no decision job {job!r}")
    dead = {(k.provider, k.model) for k in known if k.state == DEAD}
    return tuple(seat for seat in mine if (seat.provider, seat.model) not in dead)


def models_for(job: str) -> tuple[DecisionModel, ...]:
    return tuple(seat.decision_model for seat in seats_of(job))


def limits(job: str, model: DecisionModel) -> Mapping[str, float]:
    """The name of an answer -> the chance from which it counts, for the model that
    answered."""
    for seat in SEATS:
        if (seat.job, seat.provider, seat.model) == (job, model.provider, model.model):
            return seat.cutoffs
    raise KeyError(f"{model.name} has no seat on the job {job!r}")
