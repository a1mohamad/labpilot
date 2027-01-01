"""Which new findings, or planned jobs, repeat an earlier one? A small model says it.

- Findings: on 102 of six real runs, sorted by hand (29 repeats, 73 new ones), it found
  24 of the repeats and called no new one a repeat (2026-12-31).
- Jobs: of 160 planned jobs of 17 Deep runs it called 26 a repeat. These brought 7
  findings, the other 134 brought 56. Nearly all repeats came in the later rounds.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from labpilot.agent import RESULT, Finding, Job
from labpilot.llm import AllFreeTiersExhausted, decide_with, limits, models_for, yes_no
from labpilot.prompts import (
    REPEATS,
    REPEATS_NO,
    REPEATS_YES,
    SAME_JOB,
    SAME_JOB_NO,
    SAME_JOB_YES,
    repeats_text,
    same_job_text,
)

logger = logging.getLogger(__name__)

SECONDS = 6.0


def find_repeats(findings: Sequence[Finding], since: int) -> frozenset[int]:
    """The numbers of the repeats from `since` on. Nobody answers: none."""
    asked = [n for n in range(since, len(findings)) if findings[n].kind != RESULT]
    text = repeats_text([finding.what for finding in findings])
    return _said_before("repeats", text, asked, (REPEATS, REPEATS_YES, REPEATS_NO))


def new_jobs(planned: Sequence[Job], given: Sequence[Job]) -> tuple[Job, ...]:
    """The planned jobs without the ones that were given before, in other words."""
    lines = [f"{job.title}: {job.text}" for job in (*given, *planned)]
    asked = [n for n in range(len(given), len(lines)) if n]  # the first repeats nothing
    words = (SAME_JOB, SAME_JOB_YES, SAME_JOB_NO)
    out = _said_before("same_job", same_job_text(lines), asked, words)
    return tuple(job for n, job in enumerate(planned, len(given)) if n not in out)


def _said_before(
    job: str, text: str, asked: Sequence[int], words: tuple[str, str, str]
) -> frozenset[int]:
    """The numbers, from 0, that repeat an earlier line. (The text counts from 1.)"""
    if not asked:
        return frozenset()
    question, yes, no = words
    questions = {
        f"r{n}": yes_no(question.format(n=n + 1), yes=yes, no=no) for n in asked
    }
    try:
        got = decide_with(models_for(job), text, questions, total_seconds=SECONDS)
    except AllFreeTiersExhausted:
        logger.warning("%s: nobody looked for repeats, all count as new", job)
        return frozenset()
    least = limits(job, got.model)["repeats"]
    found = frozenset(n for n in asked if got.answers[f"r{n}"].value >= least)
    logger.info("%s: %d of %d were there before", job, len(found), len(asked))
    return found
