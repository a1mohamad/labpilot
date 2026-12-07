from __future__ import annotations

import json
import logging
from collections.abc import Callable, Mapping, Sequence
from functools import partial

import psycopg

from labpilot.agent import (
    MAX_QUERIES,
    PLAN_TOOL_NAME,
    Claim,
    Plan,
    PlanError,
    allowed_steps,
    default_plan,
    plan_schema,
    present_sides,
    problem_with,
    read_plan,
)
from labpilot.api.file_parts import side_files
from labpilot.api.tool_calls import ask_tool
from labpilot.ingest import Side, is_code
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import (
    PLANNER_MAX_TOKENS,
    PLANNER_VERSION,
    PlacedClaim,
    build_match,
    build_planner_pieces,
    build_planner_prompt,
    build_united,
    pieces_budget,
)
from labpilot.tokens import estimate_tokens

logger = logging.getLogger(__name__)

TOOL_DESCRIPTION = "Choose the steps LabPilot runs and what to search for."

# How many characters of a claim's quote are looked for in its file.
QUOTE_CHARS = 60


def _read(
    arguments: dict[str, object], *, sides: tuple[Side, ...], question: str
) -> Plan:
    """The plan of this answer. A plan that does not fit the question is refused."""
    made = read_plan(arguments)
    problem = problem_with(made, sides, question)
    if problem is not None:
        raise PlanError(problem)
    return made


def place_claims(
    claims: Sequence[Claim], files: Mapping[str, str]
) -> tuple[PlacedClaim, ...]:
    """The claims with the file and the lines their quote is found at.

    A claim names its part ("[paper.md · part 3]"), not its lines. Its quote is
    copied from the part, so the first characters of the quote are looked for
    in the file whose name the part holds. A claim whose quote is not found is
    left out of the file map (it is still checked by the audit).
    """
    placed: list[PlacedClaim] = []
    for claim in claims:
        head = " ".join(claim.quote.split())[:QUOTE_CHARS]
        if not head:
            continue
        for source, text in files.items():
            if source not in claim.source:
                continue
            start = _line_with(text, head)
            if start:
                end = start + claim.quote.count("\n")
                placed.append((claim.text, source, start, end))
                break
    return tuple(placed)


def _line_with(text: str, head: str) -> int:
    """The first line (from 1) that holds `head`, spaces evened out; 0 if none.

    A quote that runs over two lines is found by its start, on the first line.
    """
    for number, line in enumerate(text.split("\n"), start=1):
        if head in " ".join(line.split()):
            return number
    short = head[: QUOTE_CHARS // 2]
    for number, line in enumerate(text.split("\n"), start=1):
        if short and short in " ".join(line.split()):
            return number
    return 0


def make_planner(
    conn: psycopg.Connection,
    client: LLMClient,
    *,
    summary: Callable[[str], str] | None = None,
    claims: Callable[[str], Sequence[Claim] | None] | None = None,
) -> Callable[[str, str, str], Plan]:
    """The planner of D155: it reads, for each side, the text summary and the
    file map (U2), and the match table when both sides are code.

    `summary` gives a side's saved summary ("" when there is none), and
    `claims` the saved claims of A, or None. Both are made elsewhere: the
    planner never waits for a model call of its own before it plans.
    """

    def plan(question: str, a: str, b: str) -> Plan:
        sides = present_sides(a, b)
        if not sides:
            return default_plan(question, sides)

        ids = {"A": a, "B": b}
        # A dropped connection is a PlanError, so the default plan runs.
        files = {side: side_files(conn, ids[side], error=PlanError) for side in sides}

        texts = {side: summary(ids[side]) if summary else "" for side in sides}
        united: dict[str, str] = {}
        for side in sides:
            placed: tuple[PlacedClaim, ...] = ()
            prose = not any(is_code(source) for source in files[side])
            if side == "A" and prose and claims is not None:
                placed = place_claims(claims(a) or (), files[side])
            united[side] = build_united(files[side], placed)
        match = build_match(files["A"], files["B"]) if len(sides) == 2 else ""

        steps = allowed_steps(sides)
        tool = Tool(
            name=PLAN_TOOL_NAME,
            description=TOOL_DESCRIPTION,
            parameters=plan_schema(sides),
        )

        # The pieces get what is left of the input limit after everything else
        # is paid. The schema is counted twice: it travels in `tools` and again
        # in the JSON instruction that complete() adds.
        without = build_planner_prompt(question, "", steps, max_queries=MAX_QUERIES)
        fixed = estimate_tokens(without) + 2 * estimate_tokens(
            json.dumps(tool.parameters)
        )
        pieces = build_planner_pieces(texts, united, match, budget=pieces_budget(fixed))
        prompt = build_planner_prompt(question, pieces, steps, max_queries=MAX_QUERIES)

        made = ask_tool(
            client,
            prompt,
            tool=tool,
            max_tokens=PLANNER_MAX_TOKENS,
            read=partial(_read, sides=sides, question=question),
            errors=(PlanError,),
        )
        if made is None:
            raise PlanError("no tier gave a good plan")
        logger.info(
            "plan v%d: steps=%s, focus=%s, queries=%s",
            PLANNER_VERSION,
            list(made.steps),
            list(made.focus),
            [
                f"{query.side}: {query.text}"
                + (f" [{query.file}]" if query.file else "")
                for query in made.queries
            ],
        )
        return made

    return plan
