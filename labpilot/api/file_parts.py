from collections.abc import Sequence
from dataclasses import dataclass

import psycopg

from labpilot.api.errors import UnknownArtifactId
from labpilot.ingest import Chunk, Side
from labpilot.store import (
    SearchHit,
    StoredChunk,
    StoreError,
    UnknownArtifact,
    read_chunks,
)


@dataclass(frozen=True, slots=True)
class FileParts:
    """The parts of one stored file that a step reads, in their order.

    A prompt numbers the parts it shows ([part 0], [part 1], ...), and an answer
    names a part by that number. `texts` and `sources` are kept in the same
    order, so number n is the same part in all three.
    """

    chunks: tuple[Chunk, ...]
    texts: tuple[str, ...]
    sources: tuple[str, ...]

    @classmethod
    def of(cls, chunks: Sequence[Chunk]) -> "FileParts":
        return cls(
            chunks=tuple(chunks),
            texts=tuple(f"{chunk.header}\n{chunk.text}" for chunk in chunks),
            sources=tuple(chunk.header or chunk.source for chunk in chunks),
        )


def read_parts(
    conn: psycopg.Connection,
    artifact_id: str,
    *,
    error: type[Exception],
) -> FileParts:
    """The parts of a stored file, in their order.

    A missing artifact is the caller's mistake (404); a dropped connection is raised as
    `error`, which the step turns into "no summary" or "no claims".
    """
    try:
        stored = read_chunks(conn, artifact_id)
    except UnknownArtifact as exc:
        raise UnknownArtifactId(str(exc)) from exc
    except (StoreError, psycopg.Error) as exc:
        raise error(f"could not read {artifact_id}: {exc}") from exc

    side = artifact_id[:1]
    chunks = [as_chunk(part, side, artifact_id) for part in stored]
    if not chunks:
        raise error(f"{artifact_id} has no parts to read")
    return FileParts.of(chunks)


def as_chunk(stored: SearchHit | StoredChunk, side: Side, artifact_id: str) -> Chunk:
    """store/ -> ingest/, and entry is the only layer allowed to do it.

    Neither StoredChunk nor SearchHit carries `side` or `artifact_id`, because
    store/ is an adapter and may not import ingest/. The caller knows both: it
    passed the id, and the side came from the artifact row.
    """
    return Chunk(
        text=stored.text,
        source=stored.source,
        start_line=stored.start_line,
        end_line=stored.end_line,
        side=side,
        artifact_id=artifact_id,
        chunk_index=stored.chunk_index,
        header=stored.header,
    )
