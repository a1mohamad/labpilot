import logging
from collections.abc import Callable, Sequence
from functools import partial

import psycopg

from labpilot.agent import (
    CLAIMS_TOOL_NAME,
    RANK_TOOL_NAME,
    RESULT,
    Claim,
    ClaimsError,
    claims_schema,
    join_claims,
    rank_schema,
    read_claims,
    read_order,
)
from labpilot.api.file_parts import read_parts
from labpilot.api.tool_calls import ask_tool, at_once
from labpilot.file_kinds import is_program
from labpilot.ingest import is_text_side
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import (
    CLAIMS_KEEP,
    CLAIMS_MAX_TOKENS,
    CLAIMS_RANK_MAX_TOKENS,
    CLAIMS_VERSION,
    build_claims_prompt,
    build_rank_prompt,
    claims_fit,
    claims_groups,
)

logger = logging.getLogger(__name__)

TOOL_DESCRIPTION = "List the checkable facts that the reference states."
RANK_DESCRIPTION = "Give the order of the claims, the most important to check first."


def make_claims_extractor(
    conn: psycopg.Connection,
    client: LLMClient,
    *,
    rank: LLMClient | None = None,
    summary: Callable[[str], str] | None = None,
) -> Callable[[str], tuple[Claim, ...]]:
    """The claims of a reference that is text (a paper, a standard, a report).

    D166: a side is text when its text files hold more tokens than its code
    files, and only its text files give claims. D165: the list is complete or
    there is none, so a half list is never saved. D167: a list longer than
    CLAIMS_KEEP is put in order by `rank`, which reads the side's `summary`,
    and only the top CLAIMS_KEEP are kept, in their own order.
    """
    tool = Tool(
        name=CLAIMS_TOOL_NAME,
        description=TOOL_DESCRIPTION,
        parameters=claims_schema(),
    )

    def one_group(parts: list[str], sources: list[str]) -> tuple[Claim, ...] | None:
        claims = ask_tool(
            client,
            build_claims_prompt(parts),
            tool=tool,
            max_tokens=CLAIMS_MAX_TOKENS,
            read=partial(read_claims, sources=sources, texts=parts),
            errors=(ClaimsError,),
        )
        if claims is not None:
            logger.info(
                "claims v%d: %d claims from %d parts",
                CLAIMS_VERSION,
                len(claims),
                len(parts),
            )
        return claims

    def extract(artifact_id: str) -> tuple[Claim, ...]:
        # A dropped connection is a ClaimsError, so the answer goes on without
        # claims, like any other failure of this safety net.
        read = read_parts(conn, artifact_id, limit=None, error=ClaimsError)
        if not is_text_side((chunk.source, chunk.text) for chunk in read.chunks):
            # D146: a reference that is code states no claims to check; the
            # comparison of the chosen files reads its code instead (D155).
            logger.info("no claims of %s: it is code", artifact_id)
            return ()
        # D166: the README or the scripts beside a paper are not the paper.
        text = [
            i for i, chunk in enumerate(read.chunks) if not is_program(chunk.source)
        ]
        parts = [read.texts[i] for i in text]
        if not claims_fit(parts):
            raise ClaimsError(
                f"the reference has {len(parts)} parts and is too big to read whole"
            )
        # The model gives a part NUMBER and the code looks up the place, because
        # a model copies a number far more reliably than a file name and lines.
        sources = [read.sources[i] for i in text]
        groups = claims_groups(parts)

        def read_group(ids: Sequence[int]) -> tuple[Claim, ...] | None:
            return one_group([parts[i] for i in ids], [sources[i] for i in ids])

        answers = at_once(read_group, groups)
        missing = sum(answer is None for answer in answers)
        if missing:
            # D165: a half list would be saved and read as the whole paper.
            raise ClaimsError(
                f"no tier gave claims for {missing} of {len(groups)} groups; "
                "no claims are kept, so the next try makes them all again"
            )
        claims = join_claims([answer for answer in answers if answer is not None])
        return keep_the_top(artifact_id, claims)

    def keep_the_top(artifact_id: str, claims: tuple[Claim, ...]) -> tuple[Claim, ...]:
        if len(claims) <= CLAIMS_KEEP:
            return claims
        order = ranked(artifact_id, claims)
        kept = sorted(order[:CLAIMS_KEEP])
        logger.info("claims of %s: %d kept of %d", artifact_id, len(kept), len(claims))
        return tuple(claims[i] for i in kept)

    def ranked(artifact_id: str, claims: tuple[Claim, ...]) -> tuple[int, ...]:
        order = None
        if rank is not None:
            text = summary(artifact_id) if summary is not None else ""
            order = ask_tool(
                rank,
                build_rank_prompt([claim.text for claim in claims], text),
                tool=Tool(
                    name=RANK_TOOL_NAME,
                    description=RANK_DESCRIPTION,
                    parameters=rank_schema(),
                ),
                max_tokens=CLAIMS_RANK_MAX_TOKENS,
                read=partial(read_order, count=len(claims)),
                errors=(ClaimsError,),
            )
        if order is not None:
            return order
        # No tier ranked them: the method claims first, the reported results
        # last, each in the order they came (M55: the results are what a good
        # order drops first).
        logger.warning(
            "claims of %s: not ranked, method claims kept first", artifact_id
        )
        methods = [i for i, claim in enumerate(claims) if claim.kind != RESULT]
        results = [i for i, claim in enumerate(claims) if claim.kind == RESULT]
        return (*methods, *results)

    return extract
