"""The turn of the INVESTIGATOR: it reads the notebook, says what explains the question
and what is missing, and plans the next jobs. It reads no code; the readers do (act.py).
"""

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import Any

from labpilot.agent.cases import Load, case_of
from labpilot.agent.errors import TurnError
from labpilot.agent.job import BY_CODE, NOT_READ, RUNNING, SECOND_LOOK, Job
from labpilot.agent.mode import mode_named
from labpilot.agent.notes import Notes
from labpilot.agent.place import Place
from labpilot.agent.plan_schema import Plan
from labpilot.agent.reach import next_unread, unread
from labpilot.agent.state import State
from labpilot.agent.stop_rules import (
    MODEL_FAILED,
    NOTHING_NEW,
    NOTHING_OPEN,
    ROUND_LIMIT,
    TIME_LIMIT,
    is_quiet,
    may_not_end,
    no_time_for_a_job,
    no_time_for_a_turn,
    seconds_for_the_loop,
)
from labpilot.agent.tools import Case
from labpilot.clock import seconds_for_checks

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Turn:
    """What the prompt of one turn needs beside the state. `most`: how many jobs there
    is room for, 0 in the last turn. `must`: an empty plan is refused. `unread`: chosen
    code that nobody has read. `quiet`: the last round brought nothing new, so another
    direction is asked for."""

    number: int
    rounds: int
    most: int
    must: bool
    unread: tuple[Place, ...]
    quiet: bool


# When nobody planned a job in the first round: the plain way through a work.
ONE_WAY = Job(
    "The way through the work",
    "Follow one example from the input of the work to the result that it reports. "
    "Watch each step that changes it, each value that is set for it, and the order.",
    made_by=BY_CODE,
)

# A strong model of another family reads the best code in the background (act.py).
ANOTHER_MODEL = Job(
    "A second look",
    "Read the best code once and report everything that answers the question.",
    made_by=SECOND_LOOK,
    status=RUNNING,
)

TakeTurn = Callable[[State, Case, Turn], Plan]
# (the state, the case, how many) -> the statements of a paper as jobs.
StatementJobs = Callable[[State, Case, int], tuple[Job, ...]]


def make_think_node(
    load: Load,
    take_turn: TakeTurn,
    statement_jobs: StatementJobs,
    *,
    second_look: bool = False,
) -> Callable[[State], dict[str, Any]]:
    """`second_look`: is there a strong model that can read in the background?"""

    def think_node(state: State) -> dict[str, Any]:
        case, mode = case_of(state, load), mode_named(state.get("mode"))
        notes, number = state["notes"], state["turn"] + 1
        unseen = unread(state["reach"], notes.read)
        # Code that already had a job of its own does not come back: it is too big, or
        # its reader was silent. The end names it.
        given = {p for one in notes.jobs if one.made_by == NOT_READ for p in one.places}
        left = tuple(place for place in unseen if place not in given)
        quiet = _quiet_rounds(state)
        memory = {"turn": number, "quiet": quiet, "known": _size(notes)}
        time_left = seconds_for_the_loop(seconds_for_checks())
        if no_time_for_a_turn(time_left):
            return {**memory, "notes": notes.closed(TIME_LIMIT, unseen)}
        # So late that a new job could not be read. A job that is still open here had no
        # time for its next reading either (route.py).
        late = no_time_for_a_job(time_left)
        running = notes.running_job is not None
        done = number > 1 and is_quiet(mode, quiet, unread=bool(left)) and not running
        last = late or done or number > mode.rounds
        must = not last and may_not_end(mode, number, quiet)
        most = 0 if last else mode.jobs
        turn = Turn(number, mode.rounds, most, must, left, quiet > 0)
        try:
            plan = take_turn(state, case, turn)
        except TurnError as exc:
            # A model that fails ends no investigation: code still knows what is unread.
            logger.warning("turn %d failed, code goes on: %s", number, exc)
            plan = None
        if plan is not None:
            notes = replace(notes, chains=plan.chains, missing=plan.missing)
            notes = notes.with_absent([plan.not_here] if plan.not_here else [])
        if last:
            reason = TIME_LIMIT if late else NOTHING_NEW if done else ROUND_LIMIT
            return {**memory, "notes": notes.closed(reason, unseen)}
        jobs = list(_new_jobs(plan, notes)) if plan is not None else []
        if number == 1:
            jobs += statement_jobs(state, case, mode.statements)
        if not jobs and left:
            jobs = [_job_for_unread(next_unread(left, (), case.works))]
        if number == 1:
            another = second_look and case.looks_for_problems and not state["copied"]
            jobs = _with_the_first_ones(jobs, plan, another)
        logger.info("turn %d: %s", number, [f"{j.made_by}: {j.title}" for j in jobs])
        if not jobs and running:
            # Nothing else is left to do, so now the loop waits for it (act.py).
            return {**memory, "notes": notes}
        if not jobs:
            reason = NOTHING_OPEN if plan is not None else MODEL_FAILED
            return {**memory, "notes": notes.closed(reason, unseen)}
        return {**memory, "notes": notes.with_jobs(jobs)}

    return think_node


def _size(notes: Notes) -> tuple[int, int]:
    """What a round can add: findings, and code that was read for the first time. A
    known fact in other words is nothing new, and steps that are right do not count: a
    reader can always name some."""
    return len(notes.findings) - len(notes.repeats), len(notes.read)


def _quiet_rounds(state: State) -> int:
    """How many rounds in a row brought nothing new, up to now."""
    if state["turn"] == 0:
        return 0
    same = _size(state["notes"]) == tuple(state["known"])
    return state["quiet"] + 1 if same else 0


def _new_jobs(plan: Plan, notes: Notes) -> Sequence[Job]:
    """The planned jobs without a repeat. What is missing is a job too: a model that
    names a gap and plans nothing for it has not finished. (When its jobs were all done
    before, the gap was followed already.)"""
    held = {_plain(job.text) for job in notes.jobs}
    jobs = [job for job in plan.jobs if _plain(job.text) not in held]
    if (
        not jobs
        and not plan.not_here
        and not plan.repeated
        and plan.missing
        and _plain(plan.missing) not in held
    ):
        jobs = [Job("What is still missing", plan.missing)]
    return jobs


def _with_the_first_ones(
    jobs: list[Job], plan: Plan | None, another: bool
) -> list[Job]:
    """The jobs of round 1, with what code adds to them. A question about something that
    is not there gets none. `another`: a strong model reads too. (Not in a changed copy:
    there code shows every change, and the quick reader named them all.)"""
    if not jobs and plan is not None and plan.not_here:
        return []
    return [*(jobs or [ONE_WAY]), *([ANOTHER_MODEL] if another else [])]


def _plain(text: str) -> str:
    return " ".join(text.lower().split())


def _job_for_unread(places: tuple[Place, ...]) -> Job:
    names = ", ".join(place.label for place in places)
    text = (
        f"Nobody has read this code yet: {names}. Follow what goes into it, what it "
        "does with it, and who uses what comes out."
    )
    return Job("Code that nobody has read", text, places, made_by=NOT_READ)
