import logging
from collections.abc import Callable, Sequence

import psycopg

from labpilot.api.answering import generate
from labpilot.api.chains import for_task
from labpilot.api.errors import ApiError, GenerationUnavailable, StorageUnavailable
from labpilot.api.file_parts import read_parts
from labpilot.api.saved import (
    PARTS,
    SavedResults,
    parts_key,
    saved_summary,
    summary_key,
)
from labpilot.api.tool_calls import at_once
from labpilot.llm import LLMClient
from labpilot.prompts import (
    SUMMARY_MAX_TOKENS,
    SUMMARY_PART_MAX_TOKENS,
    SUMMARY_VERSION,
    build_final_prompt,
    build_part_prompt,
    build_whole_prompt,
    file_block,
    summary_groups,
)

logger = logging.getLogger(__name__)

# One stored part: (its file, its text).
SourcedText = tuple[str, str]


def summary_chain(client: LLMClient) -> LLMClient:
    """Return the client for the summary route."""
    return for_task(client, "summary")


def map_reduce(
    client: LLMClient, parts: Sequence[SourcedText]
) -> tuple[str, tuple[str, ...]]:
    """D144: the summary of one side, and its section summaries.

    A side that fits one group is one call, and has no sections. A bigger side
    gets one call per group, all at the same time, then one final call. A group
    whose every tier failed is left out, and the final summary says so; when
    every group failed, the error of the last one is raised.
    """
    groups = summary_groups(parts)
    if len(groups) == 1:
        prompt = build_whole_prompt(file_block(parts))
        return generate(client, prompt, max_tokens=SUMMARY_MAX_TOKENS).text, ()

    failures: list[GenerationUnavailable] = []

    def one(job: tuple[int, list[int]]) -> str:
        number, ids = job
        block = file_block([parts[i] for i in ids])
        prompt = build_part_prompt(number + 1, len(groups), block)
        try:
            return generate(client, prompt, max_tokens=SUMMARY_PART_MAX_TOKENS).text
        except GenerationUnavailable as exc:
            failures.append(exc)
            return ""

    sections = tuple(at_once(one, list(enumerate(groups))))
    written = [s for s in sections if s.strip()]
    if not written:
        if failures:
            raise failures[-1]
        raise GenerationUnavailable("no section summary was written", attempts=())
    failed = len(sections) - len(written)
    if failed:
        logger.warning("%d of %d summary groups failed", failed, len(sections))
    prompt = build_final_prompt(written, failed)
    final = generate(client, prompt, max_tokens=SUMMARY_MAX_TOKENS).text
    logger.info(
        "summary v%d: %d groups, %d failed", SUMMARY_VERSION, len(sections), failed
    )
    return final, sections


def make_summarizer(
    conn: psycopg.Connection, client: LLMClient
) -> Callable[[str], str]:
    def summarize(artifact_id: str) -> str:
        read = read_parts(conn, artifact_id, limit=None, error=StorageUnavailable)
        parts = [(chunk.source, chunk.text) for chunk in read.chunks]
        text, sections = map_reduce(client, parts)
        if sections:
            # D151: the section summaries are kept too (the planner does not
            # read them, D153; they are there for the next uses).
            SavedResults(conn).get_or_make(
                PARTS,
                parts_key(artifact_id),
                (artifact_id,),
                lambda: sections,
                quiet=True,
            )
        return text

    return summarize


def stored_summary(saved: SavedResults) -> Callable[[str], str]:
    """The summary that is saved, read only; "" when there is none.

    The planner reads the summaries this way. It runs after the summarize steps
    of the graph, which read the summary the upload stored, or make it once when
    the upload missed it, and save it. So the planner reads what they saved and
    never makes a summary itself: a summary that failed stays "" and costs no
    second call.
    """

    def summary(artifact_id: str) -> str:
        found = saved.read(summary_key(artifact_id))
        return "" if found is None else found[0]

    return summary


def or_no_summary(summarize: Callable[[str], str]) -> Callable[[str], str]:
    """The same summary, or "" when every tier failed.

    A summary is a guide, not the evidence, so the report is still written, from
    the parts alone.
    """

    def softly(artifact_id: str) -> str:
        try:
            return summarize(artifact_id)
        except GenerationUnavailable:
            logger.warning(
                "no summary of %s: every tier failed", artifact_id, exc_info=True
            )
            return ""

    return softly


def store_summary(
    conn: psycopg.Connection, client: LLMClient, artifact_id: str
) -> bool:
    """D110: make and save the summary right after a file is stored.

    It never stops the upload: when every model fails, or the database cannot
    be read, it writes a warning and returns False. Nothing is saved then, so
    the first question that needs the summary makes it. A bug in our own code
    is not caught here.
    """

    saved = SavedResults(conn)
    summarize = saved_summary(saved, make_summarizer(conn, summary_chain(client)))
    try:
        summarize(artifact_id)
    except (ApiError, psycopg.Error):
        logger.warning("no summary of %s after the upload", artifact_id, exc_info=True)
        return False

    return True
