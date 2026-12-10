"""What an upload stores beside its chunks.

The summary (D110) and, for a paper A, its claims (D165).

The two start at the same time. The claims need the summary only at the very
end, when a long list is put in order (D167), so that step alone waits for it:
the claim groups never wait for the summary calls.
"""

import logging
from concurrent.futures import Future, ThreadPoolExecutor

import psycopg

from labpilot.agent import ClaimsError
from labpilot.api.chains import for_task
from labpilot.api.claims import make_claims_extractor
from labpilot.api.errors import ApiError
from labpilot.api.saved import SavedResults, saved_claims
from labpilot.api.summaries import store_summary, stored_summary
from labpilot.ingest import Side
from labpilot.llm import LLMClient
from labpilot.timing import in_this_context

logger = logging.getLogger(__name__)


def store_at_upload(
    conn: psycopg.Connection, client: LLMClient, artifact_id: str, side: Side
) -> None:
    """Prepare the summary and claims after the artifact has been saved.

    Only side A gets claims, because only A's claims are checked (D146). A side
    that is code gets none and costs no call. When the claims cannot all be
    made, nothing is saved, and the claims step of the first question makes
    them (D165). Unexpected worker errors propagate to the caller.
    """
    with ThreadPoolExecutor(2) as pool:
        summary = pool.submit(in_this_context(store_summary), conn, client, artifact_id)
        if side == "A":
            claims = pool.submit(
                in_this_context(_store_claims), conn, client, artifact_id, summary
            )
            claims.result()
        summary.result()


def _store_claims(
    conn: psycopg.Connection,
    client: LLMClient,
    artifact_id: str,
    summary: Future[bool],
) -> None:
    saved = SavedResults(conn)
    read_summary = stored_summary(saved)

    def the_summary(artifact: str) -> str:
        # Asked only when a long list is ranked: wait for the summary call,
        # then read what it saved ("" when it failed: the rank goes on without).
        summary.result()
        return read_summary(artifact)

    extract = make_claims_extractor(
        conn,
        for_task(client, "claims"),
        rank=for_task(client, "claims_rank"),
        summary=the_summary,
    )
    try:
        saved_claims(saved, extract)(artifact_id)
    except (ClaimsError, ApiError, psycopg.Error):
        logger.warning("no claims of %s after the upload", artifact_id, exc_info=True)
