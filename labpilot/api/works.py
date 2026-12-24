"""The two sides of a question, loaded from the database once (D174)."""

from __future__ import annotations

import threading

import psycopg

from labpilot.agent import Work, Works
from labpilot.api.errors import UnknownArtifactId
from labpilot.api.file_parts import as_chunk
from labpilot.ingest import SIDES, Side
from labpilot.store import UnknownArtifact, read_chunks, read_files


class LoadedWorks:
    """Holds the works of ONE question. Every step asks here, so each side is read
    from the database at most once, and nothing of it goes into the saved state."""

    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn
        self._loaded: dict[str, Work] = {}
        self._lock = threading.Lock()

    def of(self, a: str, b: str) -> Works:
        """The works of the filled slots. An unknown id is a 404."""
        ids: dict[Side, str] = dict(zip(SIDES, (a, b), strict=True))
        return {side: self._work(side, id_) for side, id_ in ids.items() if id_}

    def _work(self, side: Side, artifact_id: str) -> Work:
        with self._lock:
            if artifact_id not in self._loaded:
                try:
                    stored = read_chunks(self._conn, artifact_id)
                    texts = read_files(self._conn, artifact_id)
                except UnknownArtifact as exc:
                    raise UnknownArtifactId(str(exc)) from exc
                chunks = [as_chunk(part, side, artifact_id) for part in stored]
                self._loaded[artifact_id] = Work(side, artifact_id, chunks, texts)
            return self._loaded[artifact_id]
