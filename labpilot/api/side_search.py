"""SEARCH BY MEANING AND WORDS inside some files of one side (D173, D174).

This is the RAG of LabPilot: embeddings find the meaning, BM25 finds the names, and
the two are fused. What is new: it looks only INSIDE the files that were chosen, it
asks the embedder for all queries in ONE call, and when the embedder does not answer
the words alone still find the code.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Collection, Sequence

import psycopg
import requests

from labpilot.agent import Work
from labpilot.api.errors import ArtifactChanged
from labpilot.embed import MIGRATION, EmbeddingError
from labpilot.ingest import Chunk
from labpilot.rerank import Ranking
from labpilot.retrieval import score_fusion
from labpilot.store import (
    SEARCH_LIMIT,
    ModelMismatch,
    StoreError,
    bm25_search,
    measure,
    search,
)

logger = logging.getLogger(__name__)

Vector = tuple[float, ...]
# (the question, the texts) -> their order, best first.
Rank = Callable[[str, Sequence[str]], Ranking]
# How many chunks the reranker reads: measured in slice 8, 10 to 30 are equally good.
RERANK_WINDOW = 20

# One more try for the embedder: a query is one short text, and a person waits. After
# that the words alone do the search.
EMBED_WAITS = (1.0,)
RETRY_EMBED_STATUSES = frozenset({429, 500, 502, 503})
# Reciprocal rank fusion over the queries: the usual constant.
RANK_CONSTANT = 60


def search_side(
    conn: psycopg.Connection,
    work: Work,
    queries: Sequence[str],
    *,
    sources: Collection[str] | None = None,
    limit: int,
    rank: Rank | None = None,
) -> tuple[Chunk, ...]:
    """The best chunks of `work` for these queries together, at most `limit`.

    A chunk that several queries find stands before one that a single query finds. With
    `rank`, a reranker reads the first RERANK_WINDOW of them against the first query (26
    instead of 23 of 39 key lines on one big pair, for 2 s, 2026-12-25).
    """
    asked = [query.strip() for query in queries if query.strip()]
    if not asked:
        return ()
    model = measure(conn, work.artifact_id).artifact.embedding_model
    vectors = _embed(asked, model)
    scores: dict[int, float] = {}
    for query, vector in zip(asked, vectors, strict=True):
        order = _ranked(conn, work.artifact_id, query, vector, model, sources)
        for place, index in enumerate(order):
            score = 1 / (RANK_CONSTANT + place)
            scores[index] = scores.get(index, 0.0) + score
    by_index = {chunk.chunk_index: chunk for chunk in work.chunks}
    best = sorted(scores, key=lambda index: (-scores[index], index))
    found = tuple(by_index[index] for index in best if index in by_index)
    if rank is not None and len(found) > limit:
        window = found[:RERANK_WINDOW]
        ranking = rank(asked[0], [chunk.text for chunk in window])
        # Ranking.order holds POSITIONS in the window, never ids. With no reranker it is
        # the order that came in.
        found = tuple(window[position] for position in ranking.order)
    return found[:limit]


def search_or_nothing(
    conn: psycopg.Connection, work: Work, queries: Sequence[str], **given
) -> tuple[Chunk, ...]:
    """The same search for the first turn, or nothing when the database does not answer:
    the places that the model named are still there."""
    try:
        return search_side(conn, work, queries, **given)
    except (StoreError, psycopg.Error):
        logger.warning("the first search in %s failed", work.side, exc_info=True)
        return ()


def _ranked(
    conn: psycopg.Connection,
    artifact_id: str,
    query: str,
    vector: Vector | None,
    model: str,
    sources: Collection[str] | None,
) -> tuple[int, ...]:
    """The chunk ids for one query, best first: meaning and words, fused."""
    dense: list[tuple[int, float]] = []
    if vector is not None:
        try:
            hits = search(
                conn,
                artifact_id,
                vector,
                model=model,
                limit=SEARCH_LIMIT,
                sources=sources,
            )
        except ModelMismatch as exc:
            raise ArtifactChanged(
                f"{artifact_id!r} was stored again while this question was running: "
                "ask again"
            ) from exc
        dense = [(hit.chunk_index, hit.score) for hit in hits]
    try:
        words = bm25_search(
            conn, artifact_id, query, limit=SEARCH_LIMIT, sources=sources
        )
    except (StoreError, psycopg.Error):
        # One channel that fails must not take the other one down.
        logger.warning("the search by words failed for %s", artifact_id, exc_info=True)
        words = ()
    sparse = [(hit.chunk_index, hit.score) for hit in words]
    return score_fusion(dense, sparse)[:SEARCH_LIMIT]


def _embed(queries: Sequence[str], model: str) -> list[Vector | None]:
    """The vectors of all queries in ONE call, or None for each: then only the words
    are searched. (Several calls at one moment broke on a VPN and lost the whole
    answer, 2026-12-25.)"""
    embedder = next((one for one in MIGRATION if one.model == model), None)
    if embedder is None:
        logger.warning("no embedder for %r any more: words only", model)
        return [None] * len(queries)
    for wait in (*EMBED_WAITS, None):
        try:
            return list(embedder.embed(list(queries), task="query").vectors)
        except EmbeddingError as exc:
            logger.warning("%s did not embed the queries: %s", embedder.name, exc)
            if wait is None or not _worth_a_wait(exc):
                break
            time.sleep(wait)
    return [None] * len(queries)


def _worth_a_wait(exc: EmbeddingError) -> bool:
    if exc.status in RETRY_EMBED_STATUSES:
        return True
    # A request that never got an answer has no status.
    broken = isinstance(exc.__cause__, requests.exceptions.RequestException)
    return exc.status is None and broken
