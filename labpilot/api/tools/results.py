"""ANALYZE RESULTS: the numbers that the works report, and what may be compared (D181).

Code finds the lines, a model says what each number is, code checks it against the text
and does every calculation. Numbers say WHAT happened, never why.
"""

from __future__ import annotations

from functools import partial

from labpilot.agent import (
    ANALYZE,
    RESULTS_TOOL_NAME,
    Action,
    Case,
    Look,
    ResultsError,
    Work,
    as_findings,
    calculated,
    read_numbers,
    results_schema,
)
from labpilot.api.tool_calls import ask_tool
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import RESULTS_MAX_TOKENS, build_results_prompt, cut
from labpilot.retrieval import lines_of, reported_numbers

# Lines around a reported number: the head of its table, the sentence it stands in.
AROUND = 4
SIDE_TOKENS = 5_000


class ResultsTool:
    name = ANALYZE

    def __init__(self, client: LLMClient) -> None:
        self._client = client

    def run(self, action: Action, case: Case) -> Look:
        places = {side: _around_numbers(work) for side, work in case.works.items()}
        silent = [side for side, text in places.items() if not text]
        if len(silent) == len(places):
            return Look(f"results: no numbers are reported in {' or '.join(silent)}")
        numbers = ask_tool(
            self._client,
            build_results_prompt(case.question, places),
            tool=Tool(
                name=RESULTS_TOOL_NAME,
                description="List the results that the works report.",
                parameters=results_schema(tuple(case.works)),
            ),
            max_tokens=RESULTS_MAX_TOKENS,
            read=partial(read_numbers, works=case.works),
            errors=(ResultsError,),
        )
        if numbers is None:
            return Look("results: no model could read the numbers", failed=True)
        line = f"read the reported results: {len(numbers)} number(s)"
        if silent:
            line += f"; {silent[0]} reports none"
        if sums := calculated(numbers):
            line += "; calculated by code: " + "; ".join(sums)
        return Look(line, findings=as_findings(numbers))


def _around_numbers(work: Work) -> str:
    """The reported lines of one side with a few lines around each."""
    blocks: list[str] = []
    ends: dict[str, int] = {}
    for one in reported_numbers(work.full_files):
        start = max(ends.get(one.source, 0) + 1, one.line - AROUND)
        end = one.line + AROUND
        if end < start:
            continue
        text = lines_of(work.full_files[one.source], start, end)
        head = "" if one.source in ends else f"--- {one.source}\n"
        blocks.append(f"{head}{text}")
        ends[one.source] = end
    return cut("\n...\n".join(blocks), SIDE_TOKENS)
