"""The model call of a READER: one job, its code, a report (docs page 45)."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import replace
from functools import partial

from labpilot.agent import (
    REPORT_TOOL_NAME,
    Case,
    Finding,
    Job,
    JudgeSuspects,
    Place,
    ReadJob,
    Report,
    State,
    TurnError,
    read_report,
    report_schema,
)
from labpilot.api.finding_lines import finding_line
from labpilot.api.job_code import SearchInside, code_for, fits_a_reader
from labpilot.api.tool_calls import ask_tool
from labpilot.api.tools.judging import Judges
from labpilot.api.tools.showing import part_of
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import JOB_MAX_TOKENS, build_job_prompt

logger = logging.getLogger(__name__)

# So many known findings stand in the prompt of a reader, the ones that matter first.
KNOWN_SHOWN = 30
# And of the suspects that the judges threw out.
REJECTED_SHOWN = 12


def make_job_reader(client: LLMClient, search: SearchInside) -> ReadJob:
    def read_job(state: State, case: Case, job: Job) -> Report | None:
        shown = {s: p for s, p in code_for(state, case, job, search).items() if p}
        whole, finds = fits_a_reader(case), case.looks_for_problems
        parts = {
            side: [part_of(case.works[side], place, links=not whole) for place in held]
            for side, held in shown.items()
        }
        sides = tuple(case.works)
        notes = state["notes"]
        report = ask_tool(
            client,
            build_job_prompt(
                case.brief,
                job.title,
                job.text,
                sides=sides,
                a=parts.get("A", ()),
                b=parts.get("B", ()),
                whole=whole,
                finds=finds,
                known=[finding_line(f) for _, f in notes.ordered[:KNOWN_SHOWN]],
                rejected=[finding_line(f) for f in notes.rejected[-REJECTED_SHOWN:]],
                told=job.told,
            ),
            tool=Tool(
                name=REPORT_TOOL_NAME,
                description="What the job found, what is right, and what is needed.",
                parameters=report_schema(sides, finds=finds),
            ),
            max_tokens=JOB_MAX_TOKENS,
            read=partial(
                read_report,
                works=case.works,
                pieces=shown,
                finds=finds,
                found_by=f"job: {job.title}",
            ),
            errors=(TurnError,),
        )
        if report is None:
            return None
        read = tuple(place for held in shown.values() for place in held)
        return replace(report, read=read)

    return read_job


def make_suspect_judge(judges: Judges) -> JudgeSuspects:
    """A mistake of B on its own is never shown without a judge (D199)."""

    def judge(
        case: Case, suspects: Sequence[Finding], read: Sequence[Place]
    ) -> tuple[Sequence[Finding], int]:
        work = case.works["B"]
        places = tuple(place for place in read if place.side == "B")
        kept, lost = judges.judged(case, work, places, suspects)
        logger.info(
            "judges: %d suspects, %d kept, %d lost", len(suspects), len(kept), lost
        )
        return kept, lost

    return judge
