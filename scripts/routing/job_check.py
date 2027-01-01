"""The weekly check of WHO is good at which small job (D220): decision_jobs.jsonl.

    python -m scripts.routing.job_check      ask them now, change nothing

decision_check.py says whether a decision model works at all. This asks each working one
the real questions of eight jobs, on 243 examples that were written or labelled by hand
(job_examples.jsonl, none of them from a closed test case). Then:

- a dead model loses its seats;
- a model moves before another one only when it is better by more than MARGIN: one
  example is already 2 to 4 points, so a smaller difference is luck;
- a working model without a seat gets the last one, when it is as good as the first
  model and there were enough examples. Its limits are the best ones on the examples.

The other two jobs (the order of the search, the places of a big work) read long texts,
so they are only measured by hand. A dead model loses its seat there too.
"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path

from labpilot.api import chat_situation, clearing, deciding, gate
from labpilot.llm.decisions import Answer, DecisionModel, decide, on_key, yes_no
from labpilot.llm.decisions.jobs import SEATS, Seat
from labpilot.llm.decisions.models import DEAD, Known
from labpilot.llm.errors import LLMError
from labpilot.llm.registry import GOOGLE_KEYS
from labpilot.prompts import (
    BELONGS,
    BELONGS_NO,
    BELONGS_YES,
    REPEATS,
    REPEATS_NO,
    REPEATS_YES,
    SAME_JOB,
    SAME_JOB_NO,
    SAME_JOB_YES,
)
from scripts.routing.refused import seat_key

FILE = Path(__file__).with_name("job_examples.jsonl")
MARGIN = 0.08
ENOUGH = 20  # with fewer answered examples nothing is said about a model
TIMEOUT = (10.0, 20.0)
# Google refuses many small calls that look almost the same (2026-12-26).
GAP = 0.35
ALL_JOBS = 330.0  # seconds for all models together
# The limits that a new model may get.
STEPS = tuple(n / 20 for n in range(1, 20))

# The loop asks about every finding or job by its number. An example holds four of them
# and asks about the last one (the text counts from 1), or about the first one of three
# findings (that text counts from 0).
LAST, FIRST = 4, 0

# The questions of the app itself, so the check can never ask in other words.
QUESTIONS: dict[str, Mapping[str, dict]] = {
    "clear": clearing.IS_CLEAR,
    "alone": clearing.STANDS_ALONE,
    "need": {"files": deciding.FILES},
    "gate": gate.SAME,
    "situation": chat_situation.ASKED,
    "repeats": {
        "repeats": yes_no(REPEATS.format(n=LAST), yes=REPEATS_YES, no=REPEATS_NO)
    },
    "same_job": {
        "repeats": yes_no(SAME_JOB.format(n=LAST), yes=SAME_JOB_YES, no=SAME_JOB_NO)
    },
    "belongs": {
        "belongs": yes_no(BELONGS.format(n=FIRST), yes=BELONGS_YES, no=BELONGS_NO)
    },
}


@dataclass(frozen=True, slots=True)
class Example:
    job: str
    wording: int
    id: str
    want: Mapping[str, bool]
    text: str


@dataclass(frozen=True, slots=True)
class Said:
    """What a model gave for one answer of one example."""

    example: str
    name: str
    chance: float
    want: bool


# (model, job) -> what it said.
Said_ = dict[tuple[str, str], list[Said]]


def load(path: Path = FILE) -> tuple[Example, ...]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return tuple(Example(**json.loads(line)) for line in lines if line.strip())


def right(said: Iterable[Said], limits: Mapping[str, float]) -> float:
    """The share of the examples in which every answer is right."""
    by: dict[str, bool] = {}
    for one in said:
        good = (one.chance >= limits[one.name]) == one.want
        by[one.example] = by.get(one.example, True) and good
    return sum(by.values()) / len(by) if by else 0.0


def best_limits(said: Iterable[Said]) -> dict[str, float]:
    """For each answer the limit with the fewest mistakes, the one nearest to the middle
    when several are equal."""
    found = {}
    said = list(said)
    for name in {one.name for one in said}:
        mine = [one for one in said if one.name == name]

        def mistakes(limit: float, mine: list[Said] = mine) -> tuple[int, float]:
            wrong = sum((one.chance >= limit) != one.want for one in mine)
            return wrong, abs(limit - 0.5)

        found[name] = min(STEPS, key=mistakes)
    return found


# ---------------------------------------------------------------------- the calls


def ask_all(
    models: Iterable[DecisionModel],
    examples: Iterable[Example],
    ask: Callable[..., Mapping[str, Answer]] = decide,
    *,
    gap: float = GAP,
    limit: float = ALL_JOBS,
) -> Said_:
    """Every model on every example, the models at the same time. A call that fails is
    left out: it says nothing about how good the model is."""
    examples = tuple(examples)
    found: Said_ = {}
    ends = time.monotonic() + limit

    def one(model: DecisionModel) -> None:
        for number, example in enumerate(examples):
            if time.monotonic() > ends:
                return
            asked = model
            if model.provider == "GOOGLE":
                asked = on_key(model, GOOGLE_KEYS[number % len(GOOGLE_KEYS)])
            questions = {n: QUESTIONS[example.job][n] for n in example.want}
            try:
                answers = ask(asked, example.text, questions, timeout=TIMEOUT)
            except LLMError:
                continue
            finally:
                time.sleep(gap)
            found.setdefault((model.name, example.job), []).extend(
                Said(example.id, name, float(answers[name].value), want)
                for name, want in example.want.items()
            )

    threads = [
        threading.Thread(target=one, args=(m,), daemon=True)
        for m in dict.fromkeys(models)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(max(0.0, ends + TIMEOUT[1] - time.monotonic()))
    return {key: list(said) for key, said in found.items()}


# ------------------------------------------------------------------ what follows


@dataclass(slots=True)
class Outcome:
    seats: tuple[Seat, ...] = ()
    notes: list[str] = field(default_factory=list)  # one line for each change
    added: list[str] = field(default_factory=list)  # the keys of the new lines
    changed: bool = False


def conclude(
    said: Said_,
    known: Iterable[Known],
    day: str,
    seats: Iterable[Seat] = SEATS,
    refused: Iterable[str] = (),
) -> Outcome:
    """The new lines of decision_jobs.jsonl. `refused`: the places that a person deleted
    from an earlier pull request (refused.py)."""
    seats, known = tuple(seats), tuple(known)
    dead = {(k.provider, k.model) for k in known if k.state == DEAD}
    out, lines, refused = Outcome(), [], set(refused)
    for job in dict.fromkeys(seat.job for seat in seats):
        old = [seat for seat in seats if seat.job == job]
        stay = [seat for seat in old if (seat.provider, seat.model) not in dead]
        for seat in old:
            if seat not in stay:
                out.notes.append(f"{job}: {seat.model} is dead and loses its place")
        # A job without any model would be an unknown job: its last line stays, and the
        # app does not ask a dead model.
        measured = [_measured(seat, said, day) for seat in stay or old[:1]]
        ordered = _in_order(measured)
        if ordered != measured:
            names = ", ".join(f"{s.model} {_percent(s)}" for s in ordered)
            out.notes.append(f"{job}: the new order is {names}")
        lines += [*ordered, *_new_seats(job, ordered, said, known, day, refused, out)]
    out.changed = bool(out.notes)
    out.seats = tuple(lines)
    return out


def _measured(seat: Seat, said: Said_, day: str) -> Seat:
    mine = said.get((seat.decision_model.name, seat.job), [])
    tested = len({one.example for one in mine})
    if tested < ENOUGH:
        return seat
    share = round(right(mine, seat.cutoffs), 2)
    return replace(seat, right=share, tested=tested, day=day)


def _in_order(seats: list[Seat]) -> list[Seat]:
    """The old order, but a clearly better model stands before a weaker one."""
    ordered: list[Seat] = []
    for seat in seats:
        place = next(
            (n for n, other in enumerate(ordered) if _clearly_better(seat, other)),
            len(ordered),
        )
        ordered.insert(place, seat)
    return ordered


def _clearly_better(one: Seat, other: Seat) -> bool:
    """Only two numbers of the same day and the same examples can be compared."""
    if one.right is None or other.right is None or one.day != other.day:
        return False
    return one.right > other.right + MARGIN


def _new_seats(
    job: str,
    ordered: list[Seat],
    said: Said_,
    known: Iterable[Known],
    day: str,
    refused: set[str],
    out: Outcome,
) -> list[Seat]:
    if job not in QUESTIONS or not ordered or ordered[0].day != day:
        return []
    have, first = {(s.provider, s.model) for s in ordered}, ordered[0]
    new = []
    for k in known:
        mine = said.get((k.name, job), [])
        tested = len({one.example for one in mine})
        key = seat_key(job, k.provider, k.model)
        if k.state == DEAD or (k.provider, k.model) in have or key in refused:
            continue
        if tested < ENOUGH:
            continue
        # The names of the seats that are there: a new model needs a limit for each.
        limits = {**dict.fromkeys(first.cutoffs, 0.5), **best_limits(mine)}
        share = round(right(mine, limits), 2)
        if share < (first.right or 0.0):
            continue
        seat = Seat(job, k.provider, k.model, first.wording, limits, share, tested, day)
        out.notes.append(f"{job}: {k.model} is new, the last one, {_percent(seat)}")
        out.added.append(key)
        new.append(seat)
    return new


def _percent(seat: Seat) -> str:
    return "not measured" if seat.right is None else f"{seat.right:.0%}"


def main() -> None:
    from labpilot.llm.decisions import DECISION_MODELS, working
    from scripts.routing._common import check_network, load_env, today
    from scripts.routing.decision_check import has_key

    load_env()
    check_network(required=False)
    said = ask_all([m for m in working() if has_key(m)], load())
    for (model, job), mine in sorted(said.items(), key=lambda item: item[0][::-1]):
        seat = next(
            (s for s in SEATS if (s.decision_model.name, s.job) == (model, job)), None
        )
        limits = seat.cutoffs if seat else best_limits(mine)
        tested = len({one.example for one in mine})
        place = "" if seat else "  (no place on this job; its best limits)"
        print(f"{job:10s} {model:42s} {right(mine, limits):4.0%} of {tested}{place}")
    for note in conclude(said, DECISION_MODELS, today()).notes:
        print("would change:", note)


if __name__ == "__main__":
    main()
