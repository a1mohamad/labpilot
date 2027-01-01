"""The STATEMENTS of a paper as jobs: rules that were written before anybody saw the
code of the person (docs page 45).

Such a rule is a good check: 31 of 32 statements were judged right when each one stood
alone (slice 7). A rule that a reader writes after the code only repeats the code.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from labpilot.agent import METHOD, STATEMENTS, Case, Claim, Job, State
from labpilot.llm import AllFreeTiersExhausted, decide_with, models_for, yes_no
from labpilot.prompts import DEPENDS_ON, statements_job, statements_text

logger = logging.getLogger(__name__)

# How many statements one reader checks, and how many get a chance.
IN_ONE_JOB = 8
ASKED = 60
SECONDS = 10.0


def statement_jobs(state: State, case: Case, most: int) -> tuple[Job, ...]:
    """At most `most` statements, the ones first on which the answer depends."""
    if set(case.works) != {"A", "B"} or not case.works["A"].is_text or not most:
        return ()
    rules = [claim for claim in state.get("claims", ()) if claim.kind == METHOD]
    best = _in_order(case.question, rules[:ASKED])[:most]
    groups = [best[n : n + IN_ONE_JOB] for n in range(0, len(best), IN_ONE_JOB)]
    return tuple(
        Job(
            f"Statements of A, part {number}",
            statements_job([claim.text for claim in group]),
            made_by=STATEMENTS,
        )
        for number, group in enumerate(groups, start=1)
    )


def _in_order(question: str, rules: Sequence[Claim]) -> list[Claim]:
    """The rules by their chance. When nobody gives one they keep the order of the
    upload, which put the important ones first (D167)."""
    if not rules:
        return []
    text = statements_text(question, [claim.text for claim in rules])
    asked = {str(n): yes_no(DEPENDS_ON.format(n=n)) for n in range(len(rules))}
    try:
        got = decide_with(models_for("places")[:1], text, asked, total_seconds=SECONDS)
    except AllFreeTiersExhausted:
        logger.warning("no decision model put the statements in order")
        return list(rules)
    chance = [float(got.answers[str(n)].value) for n in range(len(rules))]
    return [rules[n] for n in sorted(range(len(rules)), key=lambda n: -chance[n])]
