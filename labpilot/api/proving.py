"""The model call of the SECOND READER: are the main findings true?

The quick model reads them once more with a fresh prompt. A strong model did this before
and was silent in 27 of 40 calls: each one cost a minute, and it held the only strong
account right before the answer. After such a silence the weaker model wrote 22 of 25
answers, else 10 of 38 (2026-12-31). So the strong one writes the answer now, and reads
the lines of every finding for it.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from functools import partial

from labpilot.agent import (
    CHECK_TOOL_NAME,
    BugsError,
    Case,
    CheckFindings,
    Finding,
    Place,
    after_check,
    check_schema,
    fits_whole,
    read_checks,
    without_repeats,
)
from labpilot.api.finding_lines import finding_line
from labpilot.api.tool_calls import ask_tool, at_once
from labpilot.api.tools.showing import part_of, within
from labpilot.ingest import Side
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import CHECK_MAX_TOKENS, build_check_prompt

logger = logging.getLogger(__name__)

# What it reads: all of a small work, else the code around the findings and the
# functions that this code uses.
CHECK_TOKENS = 20_000
# It works an example for each finding.
CHECKED_AT_ONCE = 6
CHECK_FINDINGS = Tool(
    name=CHECK_TOOL_NAME,
    description="Give one verdict for each finding.",
    parameters=check_schema(),
)


def make_finding_checker(reader: LLMClient) -> CheckFindings:
    def check(case: Case, findings: Sequence[Finding]) -> list[Finding]:
        starts = range(0, len(findings), CHECKED_AT_ONCE)
        groups = [findings[n : n + CHECKED_AT_ONCE] for n in starts]
        answers = at_once(partial(_verdicts, reader, case), groups)
        silent = answers.count(None)
        logger.info("second reader: %d findings, %d silent", len(findings), silent)
        return [
            after_check(finding, (verdicts or {}).get(place))
            for group, verdicts in zip(groups, answers, strict=True)
            for place, finding in enumerate(group)
        ]

    return check


def _verdicts(reader: LLMClient, case: Case, group: Sequence[Finding]):
    whole = fits_whole(case.works)
    parts = {
        side: [part_of(case.works[side], place, links=not whole) for place in places]
        for side, places in _read(case, group, whole).items()
    }
    return ask_tool(
        reader,
        build_check_prompt(
            case.brief,
            [finding_line(finding) for finding in group],
            a=parts.get("A", ()),
            b=parts.get("B", ()),
            sides=tuple(case.works),
        ),
        tool=CHECK_FINDINGS,
        max_tokens=CHECK_MAX_TOKENS,
        read=partial(read_checks, count=len(group), works=case.works),
        errors=(BugsError,),
    )


def _read(
    case: Case, findings: Sequence[Finding], whole: bool
) -> dict[Side, tuple[Place, ...]]:
    if whole:
        return {side: work.whole() for side, work in case.works.items()}
    around = [place for finding in findings for place in finding.places]
    behind = [
        place
        for side, work in case.works.items()
        for place in work.behind([p for p in around if p.side == side])
    ]
    wanted = without_repeats(tuple(dict.fromkeys((*around, *behind))))
    read, _ = within(case.works, wanted, CHECK_TOKENS)
    return {side: tuple(p for p in read if p.side == side) for side in case.works}
