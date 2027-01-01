"""One ROUND OF READING: every open job gets a reader, and code writes down what came
back and opens what the readers asked for (docs page 45).

A reader that asked for code goes on with the same job in the next pass, with this code
in front of it. Before, 24 of 40 pieces that the agent opened never reached a prompt.
The suspects of ALL readers go to the judges together, and only the new ones: with a
judge call for each reader the calls blocked each other for a minute (2026-12-31).
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from typing import Any, Protocol

from labpilot.agent.action import READ, TEXT_SEARCH, Action
from labpilot.agent.cases import Load, case_of
from labpilot.agent.finding import BUG, MAY_CHANGE, PROBABLE, Finding, weight
from labpilot.agent.job import Job
from labpilot.agent.need import BUGS
from labpilot.agent.notes import Notes, same, without_same
from labpilot.agent.place import Place, without_repeats
from labpilot.agent.reach import is_read
from labpilot.agent.repeats import FindRepeats, with_repeats
from labpilot.agent.report_schema import Report
from labpilot.agent.run_actions import Tools, run_actions
from labpilot.agent.state import State
from labpilot.agent.stop_rules import seconds_for_the_loop
from labpilot.agent.tools import Case, Look
from labpilot.clock import seconds_for_checks
from labpilot.timing import in_this_context

logger = logging.getLogger(__name__)

READERS_AT_ONCE = 5
# The model in the background has its own limit, this one is only for a run without a
# clock.
LONGEST_WAIT = 120.0

# The report of one reader about one job, or None when no model answered.
ReadJob = Callable[[State, Case, Job], Report | None]


class StillReading(Exception):
    """The model in the background is not ready yet."""


class SecondLook(Protocol):
    """A strong model reads the best code in the background. It needs 70 to 85 seconds,
    and the readers of a round 10 to 45: a round that waited for it lost half of the
    time of the loop, and in 8 of 13 runs it said nothing (2026-12-31)."""

    def start(self, state: State, case: Case) -> None:
        """Begin; a second call does nothing."""

    def report(self, seconds: float) -> Report | None:
        """What it found, None when it was silent. Raises StillReading when it is not
        ready after so many seconds."""


# (the case, the suspects, the code that was read) -> the ones that are confirmed, and
# how many had no judge.
JudgeSuspects = Callable[
    [Case, Sequence[Finding], Sequence[Place]], tuple[Sequence[Finding], int]
]


def make_act_node(
    load: Load,
    read_job: ReadJob,
    judge: JudgeSuspects,
    tools: Tools,
    repeats: FindRepeats,
    second_look: SecondLook | None = None,
) -> Callable[[State], dict[str, Any]]:
    def act_node(state: State) -> dict[str, Any]:
        case, notes = case_of(state, load), state["notes"]
        numbers, running = notes.open_jobs, notes.running_job
        if running is not None:
            second_look.start(state, case)

        def read(number: int) -> Report | None:
            return read_job(state, case, notes.jobs[number])

        with ThreadPoolExecutor(min(len(numbers), READERS_AT_ONCE) or 1) as pool:
            reports = list(pool.map(in_this_context(read), numbers))
        if running is not None:
            try:
                # Only a loop that has nothing else to do waits for it.
                wait = 0.0 if numbers else _seconds_to_wait()
                reports.append(second_look.report(wait))
                numbers = (*numbers, running)
            except StillReading:
                pass
        notes, reports = _judged(notes, reports, case, judge)
        for number, report in zip(numbers, reports, strict=True):
            notes = _written(notes, number, report, case, tools)
        notes = with_repeats(notes, len(state["notes"].findings), repeats)
        lines = [f"{job.title}: {job.status}, {job.result}" for job in notes.jobs]
        logger.info("jobs: %s", lines)
        return {"notes": notes}

    return act_node


def _seconds_to_wait() -> float:
    return min(max(seconds_for_the_loop(seconds_for_checks()), 0.0), LONGEST_WAIT)


def _needs_a_judge(finding: Finding, case: Case) -> bool:
    """A mistake of B always does. A difference that both sides show by their lines does
    not. When the person asks for mistakes, "B does not do it" is a claim about a
    mistake too: it told four methods of a handbook that B never meant to have."""
    return finding.kind == BUG or (case.wants == BUGS and finding.missing == "B")


def _judged(
    notes: Notes,
    reports: Sequence[Report | None],
    case: Case,
    judge: JudgeSuspects,
) -> tuple[Notes, list[Report | None]]:
    """The reports with only the suspects that a judge confirmed. A suspect that is
    known, or that was thrown out before, is not judged again."""
    held = (*notes.findings, *notes.rejected)
    suspects = without_same(
        finding
        for report in reports
        if report is not None
        for finding in report.findings
        if _needs_a_judge(finding, case) and not any(same(finding, one) for one in held)
    )
    kept: Sequence[Finding] = ()
    if suspects:
        read = [p for report in reports if report is not None for p in report.read]
        kept, lost = judge(case, suspects, without_repeats(tuple(dict.fromkeys(read))))
        if lost:
            line = f"{lost} suspect(s) of the readers had no judge"
            notes = replace(notes, failed=(*notes.failed, line))
        else:
            out = [s for s in suspects if not any(same(s, one) for one in kept)]
            # One voice may not close a case that two readers opened on their own: the
            # quick judge called the main cause of a question "false" (2026-12-31).
            again = [s for s in out if _readers_of(s, reports) > 1]
            kept = [*kept, *map(_with_a_doubt, again)]
            notes = notes.with_rejected([s for s in out if s not in again])

    def confirmed(finding: Finding) -> Finding | None:
        known = any(same(finding, one) for one in notes.findings)
        if known or not _needs_a_judge(finding, case):
            return finding  # a known one was judged before: one more reader saw it
        return next((one for one in kept if same(finding, one)), None)

    return notes, [
        None
        if report is None
        else replace(
            report,
            findings=tuple(without_same(filter(None, map(confirmed, report.findings)))),
        )
        for report in reports
    ]


def _readers_of(suspect: Finding, reports: Sequence[Report | None]) -> int:
    """How many readers of this round reported it."""
    held = [report.findings for report in reports if report is not None]
    return sum(any(same(suspect, one) for one in found) for found in held)


def _with_a_doubt(suspect: Finding) -> Finding:
    """For the second reader and for the answer, who read the code again."""
    how = f"{suspect.how} (Two readers say it, and a quick judge denies it.)".strip()
    return replace(suspect, sure=PROBABLE, effect=MAY_CHANGE, how=how)


def _written(
    notes: Notes, number: int, report: Report | None, case: Case, tools: Tools
) -> Notes:
    """The notebook with one report."""
    job = notes.jobs[number]
    if report is None:
        return notes.with_job(number, job.after_silence())
    before = len(notes.findings)
    notes = notes.with_read(report.read).with_fine(report.fine)
    notes = notes.with_findings(sorted(report.findings, key=weight))
    asked, told, absent = open_needs(report.needs, case, tools)
    new = tuple(place for place in asked if not is_read(place, report.read))
    fresh = tuple(line for line in told if line not in job.told)
    result = f"{len(notes.findings) - before} new finding(s), {len(report.fine)} right"
    notes = notes.with_absent(absent).with_open(new)
    return notes.with_job(number, job.after_reading(result, new, fresh))


def open_needs(
    needs: Sequence[Action], case: Case, tools: Tools
) -> tuple[tuple[Place, ...], tuple[str, ...], tuple[str, ...]]:
    """(the code that the tools opened, what a search of a whole side showed, the names
    that are nowhere in the uploaded files)."""
    asked: list[Place] = []
    told: list[str] = []
    absent: list[str] = []
    for action, look in run_actions(needs, case, tools):
        asked += look.places
        if action.tool == TEXT_SEARCH:
            told.append(look.line)
        if action.tool != READ or look.places:
            continue
        # No place has this name, but a line may hold it: an attribute, a setting.
        side, name = _named(action)
        hits = _by_text(action, name, case, tools)
        if hits is not None:
            asked += hits.places
            told.append(hits.line)
        elif case.works[side].find(name) is None:
            absent.append(f"{side}: {name}")
    return without_repeats(tuple(dict.fromkeys(asked))), tuple(told), tuple(absent)


def _named(action: Action) -> tuple[str, str]:
    return ("A", action.a[0]) if action.a else ("B", action.b[0])


def _by_text(action: Action, name: str, case: Case, tools: Tools) -> Look | None:
    """The lines that hold the name, or its last part: "train.py::Trainer.fit" is looked
    for as "Trainer.fit" and then as "fit". None when no line has it."""
    whole = name.split("::")[-1].split("/")[-1].strip().removesuffix("()")
    for words in dict.fromkeys((whole, whole.split(".")[-1])):
        look_for = Action(TEXT_SEARCH, a=action.a, b=action.b, text=words)
        ((_, hits),) = run_actions([look_for], case, tools)
        if hits.places:
            return hits
    return None
