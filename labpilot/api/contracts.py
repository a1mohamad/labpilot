from __future__ import annotations

from dataclasses import dataclass

from labpilot.ingest import Chunk
from labpilot.llm import LLMResult
from labpilot.store import ArtifactRecord


@dataclass(frozen=True, slots=True)
class Artifact:
    name: str
    raw: bytes


@dataclass(frozen=True, slots=True)
class Comparison:
    result: LLMResult
    # The parts the answer was made from. Its citations are resolved against them.
    chunks: tuple[Chunk, ...]
    prompt: str

    # How many parts each side HOLDS, so the page can say "25 of 120" and never that
    # a work was read whole when it was not. None for a chat answer.
    totals: dict[str, int] | None = None

    # D104: the steps whose results were READ from an earlier analysis of the
    # same files (claims, differences, bugs), so the page can say so.
    reused: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class Ingested:
    artifact: ArtifactRecord
    chunks: int
    ingest_minutes: float


@dataclass(frozen=True, slots=True)
class Question:
    """The run is paused: the person is asked one question (D109).

    The graph is saved at the pause. The next call with the same `thread_id` and
    a `reply` (the empty text is a skip) goes on from there.
    """

    text: str
