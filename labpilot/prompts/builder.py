from __future__ import annotations

import logging
from collections.abc import Mapping

from labpilot.ingest import Chunk
from labpilot.prompts.context import build_context
from labpilot.prompts.followups import KEPT_ANSWER_CHARS, last_answer_block
from labpilot.prompts.instructions import Instructions
from labpilot.tokens import estimate_tokens

logger = logging.getLogger(__name__)

# D163: 30,000 until 2026-12-07; +3,200 for the map-reduce summaries, so the
# evidence keeps the room it had (the summaries are paid from PROMPT_EXTRAS).
PROMPT_BUDGET = 33_200
# On the search path the reference A is read WHOLE when it is at most this
# size (section 25.6: a search over a small paper left out the very sections
# the answer needed). B is always searched on that path.
A_WHOLE_TOKENS = 10_000


PRIOR_HEADING = "ALREADY FOUND IN SIDE B"
SUMMARIES_NOTE = (
    "SUMMARIES - a short guide, written by a fast model. The parts below are the "
    "evidence: where a summary and a part disagree, trust the part."
)

# D163: the answer reads the WHOLE map-reduce summary (D144). Measured on 34
# summaries (17 study pairs x 2 sides, 1 run, Gemini 3.5 Flash-Lite): median
# 1,311 estimated tokens, largest 1,727. This cap only stops a broken answer that
# ignored the prompt's 700-word limit; no measured summary comes near it.
SUMMARY_SAFETY_TOKENS = 2_100

# What the prompt carries BESIDES the evidence, the instruction and the
# outline, and that `fits_whole` cannot see because it runs before the prompt
# exists: two summaries of at most SUMMARY_SAFETY_TOKENS with their note and
# headings, and the last-answer excerpt of at most 2,000 characters (677
# tokens). About 4,950 tokens at the largest; 5,200 leaves room for the
# separators. A test builds the largest of each and checks it stays under.
PROMPT_EXTRAS_TOKENS = 5_200


def _safe(text: str, side: str) -> str:
    """The summary whole; cut only when it is past SUMMARY_SAFETY_TOKENS."""
    if estimate_tokens(text) <= SUMMARY_SAFETY_TOKENS:
        return text
    logger.warning(
        "the summary of side %s is %d tokens, past %d: cut",
        side,
        estimate_tokens(text),
        SUMMARY_SAFETY_TOKENS,
    )
    kept: list[str] = []
    used = 0
    for line in text.split("\n"):
        cost = estimate_tokens(line + "\n")
        if used + cost > SUMMARY_SAFETY_TOKENS:
            break
        kept.append(line)
        used += cost
    if not kept:  # one very long line: cut inside it
        kept = [text[: SUMMARY_SAFETY_TOKENS * 3]]
    return "\n".join([*kept, "(cut)"])


def _summaries_block(summaries: Mapping[str, str] | None) -> str:
    written = [
        f"SUMMARY OF SIDE {side}\n\n{_safe(text.strip(), side)}"
        for side, text in sorted((summaries or {}).items())
        if text.strip()
    ]
    return "\n\n".join([SUMMARIES_NOTE, *written]) if written else ""


def build_prompt(
    chunks: tuple[Chunk, ...],
    selected: tuple[Chunk, ...],
    *,
    question: str,
    instructions: Instructions,
    prior: str = "",
    totals: dict[str, int] | None = None,
    summaries: Mapping[str, str] | None = None,
    last_answer: str = "",
) -> str:
    if not question.strip():
        raise ValueError("question must not be empty")

    ending = f"{instructions.closing}\n\nQUESTION: {question.strip()}"
    blocks = [instructions.header]
    if summary_block := _summaries_block(summaries):
        blocks.append(summary_block)
    blocks.append(build_context(chunks, selected, totals=totals))
    if prior.strip():
        blocks.append(f"{PRIOR_HEADING}\n\n{prior.strip()}")
    if answer_block := last_answer_block(last_answer, KEPT_ANSWER_CHARS):
        blocks.append(answer_block)
    blocks.append(ending)

    return "\n\n\n".join(blocks)


def reserve(
    chunks: tuple[Chunk, ...],
    *,
    question: str,
    instructions: Instructions,
    prior: str = "",
    summaries: Mapping[str, str] | None = None,
    last_answer: str = "",
) -> int:
    # The empty prompt already carries the WHOLE outline, because build_prompt
    # renders it with nothing selected - so the outline is counted exactly, at
    # whatever level of the ladder it chose.
    #
    # What is deliberately NOT added is an id prefix per chunk. That term used
    # to sit here, charging `B-1234  ` for every chunk in the corpus though
    # only the SELECTED handful is ever printed in the TEXT block. It was
    # always an over-estimate; the per-chunk outline merely hid it. Measured
    # 2026-09-14 on an 8,333-chunk upload once the outline went per file:
    #
    #     outline      26 tokens
    #     prefixes 24,899 tokens   <- 96% of a 26,000 budget, for names
    #                                 that would never be rendered
    #
    # so it let 4 chunks through instead of hundreds, and the outline fix
    # would have bought almost nothing. The real per-chunk overhead is about 3
    # tokens on a chunk of ~350, and it belongs in the SELECTOR, which charges
    # per chunk as it packs - that is step 3's rewrite. Until then the small
    # under-estimate is caught by the caller's own check that the finished
    # prompt fits.
    empty = build_prompt(
        chunks,
        (),
        question=question,
        instructions=instructions,
        prior=prior,
        summaries=summaries,
        last_answer=last_answer,
    )

    return estimate_tokens(empty)
