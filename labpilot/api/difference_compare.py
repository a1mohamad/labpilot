"""The comparison of the chosen files, answer v2 (D155; M46, M47).

The planner named files on each side. This step reads them WHOLE (notebooks
without their outputs), adds +S (the definitions they use from other files of
the same side, 8K tokens a side), adds the candidates made by code (the match
table and the one-side lists), and asks ONE model call for every difference,
file pair by file pair. Each line of the answer becomes one Difference.

These findings do not go to the judges: the call read the code of both sides
itself, and the study measured them without a judge.
"""

from __future__ import annotations

import logging

import psycopg

from labpilot.agent import (
    COMPARE,
    DIFFERS,
    Chosen,
    Difference,
    DifferencesError,
    resolve_names,
)
from labpilot.api.file_parts import side_files
from labpilot.llm import AllFreeTiersExhausted, LLMClient
from labpilot.prompts import (
    COMPARE_MAX_TOKENS,
    COMPARE_VERSION,
    build_candidates,
    build_compare_prompt,
    compare_lines,
    reading_text,
)
from labpilot.retrieval import definition_slices

logger = logging.getLogger(__name__)


def _source_in(text: str, named: tuple[str, ...]) -> str:
    """The first named file this side's words mention, or ""."""
    for source in named:
        if source in text or source.rsplit("/", 1)[-1] in text:
            return source
    return ""


def compared_differences(answer: str, named_b: tuple[str, ...]) -> list[Difference]:
    """The answer's lines as Differences. The line itself is the text."""
    found: list[Difference] = []
    for what, a_side, b_side in compare_lines(answer):
        found.append(
            Difference(
                kind=DIFFERS,
                text=f"{what}. A: {a_side}. B: {b_side}.",
                source=_source_in(b_side, named_b),
                quote="",
                found_by=COMPARE,
            )
        )
    return found


def run_compare(
    conn: psycopg.Connection,
    client: LLMClient,
    a_id: str,
    b_id: str,
    chosen: Chosen,
) -> tuple[list[Difference], bool]:
    """The differences in the chosen files, and whether a tier answered.

    Nothing is asked when the plan named no stored file of either side: then the
    caller compares the old way.
    """
    files = {
        "A": side_files(conn, a_id, error=DifferencesError),
        "B": side_files(conn, b_id, error=DifferencesError),
    }
    named = {side: resolve_names(chosen.named(side), files[side]) for side in files}
    if not (named["A"] or named["B"]):
        logger.info("compare: the plan named no stored file, %s", chosen)
        return [], False

    texts: dict[str, str] = {}
    for side in ("A", "B"):
        slices = definition_slices(files[side], named[side])
        ranges = [(s.source, s.start, s.end) for s in slices]
        texts[side], left_out = reading_text(files[side], named[side], ranges)
        if left_out:
            logger.warning("compare: %s files too big to send: %s", side, left_out)

    prompt = build_compare_prompt(
        chosen.question,
        texts["A"],
        texts["B"],
        build_candidates(files["A"], files["B"]),
    )
    try:
        result = client.generate(prompt, max_tokens=COMPARE_MAX_TOKENS)
    except AllFreeTiersExhausted as exc:
        logger.warning("no tier answered the comparison (%d tried)", len(exc.attempts))
        return [], False

    found = compared_differences(result.text or "", named["B"])
    logger.info(
        "compare v%d: %d differences from %d + %d named files (%s, tier %s)",
        COMPARE_VERSION,
        len(found),
        len(named["A"]),
        len(named["B"]),
        result.model,
        result.tier,
    )
    return found, True
