import logging
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import psycopg

from labpilot.agent import (
    NOTHING_CHOSEN,
    Chosen,
    Difference,
    DifferencesError,
    merged_findings,
)
from labpilot.api.difference_audit import run_audit
from labpilot.api.difference_compare import run_compare
from labpilot.api.difference_review import Merge, finding_line, judge
from labpilot.api.difference_scan import run_scan
from labpilot.api.file_parts import read_parts
from labpilot.llm import LLMClient
from labpilot.prompts import (
    AUDIT_VERSION,
    DIFFERENCES_READ_TOKENS,
    REVIEW_VERSION,
    SCAN_A_TEXT_TOKENS,
    SCAN_VERSION,
)
from labpilot.timing import in_this_context

logger = logging.getLogger(__name__)

FindDifferences = Callable[[str, str, Sequence[str], Chosen], tuple[Difference, ...]]


def audit_and_scan(
    conn: psycopg.Connection,
    clients: tuple[LLMClient, LLMClient, LLMClient],
    a_id: str,
    b_id: str,
    facts: Sequence[str],
) -> list[Difference] | None:
    """The judged findings of the audit and the scan; None if none answered.

    `clients` are the audit, the scan and the judge, in that order.
    """
    audit, scan, judge_client = clients
    a = read_parts(conn, a_id, limit=None, error=DifferencesError)
    b = read_parts(conn, b_id, limit=DIFFERENCES_READ_TOKENS, error=DifferencesError)
    # The scan reads what A states: A's own text when it is small, else its
    # list of facts. A that is too big and has no facts cannot be compared.
    reference = a.text if a.tokens <= SCAN_A_TEXT_TOKENS else "\n".join(facts)
    if not reference.strip():
        raise DifferencesError("A is too big to read and has no list of facts")

    # The audit (A to B) and the scan (B to A) do not need each other, so
    # they run at the same time.
    with ThreadPoolExecutor(2) as pool:
        audited_job = (
            pool.submit(in_this_context(run_audit), audit, facts, b) if facts else None
        )
        scanned_job = pool.submit(in_this_context(run_scan), scan, reference, b)
        audited, audit_answered = audited_job.result() if audited_job else ([], False)
        scanned, scan_answered = scanned_job.result()
    if not (audit_answered or scan_answered):
        return None

    found = [replace(d, evidence=b.chunk_for(d.source)) for d in [*audited, *scanned]]
    kept = judge(judge_client, found, b, reference) if found else []
    logger.info(
        "differences (audit v%d, scan v%d, review v%d): %d found, "
        "%d kept by the judges",
        AUDIT_VERSION,
        SCAN_VERSION,
        REVIEW_VERSION,
        len(found),
        len(kept),
    )
    return kept


def make_find_differences(
    conn: psycopg.Connection,
    *,
    audit: LLMClient,
    scan: LLMClient,
    judge_client: LLMClient,
    merge: Merge,
    compare: LLMClient | None = None,
) -> FindDifferences:
    """The differences between A and B (section 29.9, D96 to D98; D146, D155).

    With `compare` and a plan that named files, ONE call reads the chosen files
    of both sides and lists the differences (answer v2). The audit and the scan
    still run when A gave facts (a paper or a standard: D146), and they are the
    fallback when the comparison could not run. The judges read only the audit
    and the scan; `merge` groups the findings that make the same point.
    """

    def find(
        a_id: str,
        b_id: str,
        facts: Sequence[str],
        chosen: Chosen = NOTHING_CHOSEN,
    ) -> tuple[Difference, ...]:
        compared: list[Difference] = []
        compare_answered = False
        if compare is not None and not chosen.empty:
            compared, compare_answered = run_compare(conn, compare, a_id, b_id, chosen)

        # D146: with no facts (A is code) the comparison does the audit's job.
        checked: list[Difference] = []
        if facts or not compare_answered:
            clients = (audit, scan, judge_client)
            reviewed = audit_and_scan(conn, clients, a_id, b_id, facts)
            if reviewed is None and not compare_answered:
                raise DifferencesError("no tier answered the audit or the scan")
            checked = reviewed or []

        if not checked:
            # One call wrote the list, so there is nothing to merge.
            return tuple(compared)
        every = [*compared, *checked]
        groups = merge({n: finding_line(d) for n, d in enumerate(every)})
        shown = merged_findings(every, groups)
        logger.info(
            "differences: %d compared, %d checked, %d after the merge",
            len(compared),
            len(checked),
            len(shown),
        )
        return tuple(shown)

    return find
