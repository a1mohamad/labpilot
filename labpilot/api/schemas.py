from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AttemptOut(BaseModel):
    tier: int = Field(description="Position in the fallback chain.")
    model: str = Field(description="Model that was asked and did not answer.")
    error: str = Field(description="Why that tier failed, in its own words.")


class SideChunks(BaseModel):
    total: int = Field(description="Parts the artifact was cut into.")
    sent: int = Field(description="Parts whose text reached the model.")


class CitationOut(BaseModel):
    chunk_id: str = Field(description="Part the model pointed at, e.g. B-17.")
    quote: str = Field(description="Line the model quoted, as it wrote it.")
    source: str = Field(description="File the line really lives in.")
    line: int = Field(description="Line number we counted, never the model.")
    text: str = Field(description="The line as our own copy holds it.")
    unique: bool = Field(description="False when the quote matches more than one line.")


class CompareRequest(BaseModel):
    """Up to two stored artifacts, and a question.

    JSON, not multipart, because there are no files left to upload - that is
    the whole point of the split: ingest is paid once at POST /artifacts, and
    what crosses the wire each turn is a question.

    NO id, ONE id or TWO ids are all valid. With none the question is a chat
    question; with one it is a question about that file; with two it is the
    comparison. A missing id is left out or null, and a blank one counts as
    missing, so a page can send what it holds without checking first.

    `question` is deliberately NOT constrained here. A blank one must come back
    through our own envelope as `invalid_question`; a min_length would make
    FastAPI answer in ITS shape instead, and a client would have to parse two
    different error formats from one endpoint.
    """

    a: str | None = Field(
        default=None,
        description="Artifact id of the reference - what SAYS what should "
        "happen. Returned by POST /artifacts. Leave it out when there is none.",
        examples=["A-9f2c1b7e4d3a5c60"],
    )
    b: str | None = Field(
        default=None,
        description="Artifact id of the subject - the thing that actually "
        "runs. Must be the opposite side to `a`. Leave it out when there is none.",
        examples=["B-3e8a04f1c927bd55"],
    )
    question: str = Field(
        description="What to ask of the pair. It steers the answer AND is the "
        "retrieval query, so re-wording it changes which parts are found.",
        examples=["Compare these and explain why the results diverge."],
    )
    thread_id: str | None = Field(
        default=None,
        description="The chat this question belongs to. Leave it out on the "
        "first message: the reply carries the id to send from then on.",
    )
    reply: str | None = Field(
        default=None,
        description="The answer to the question a paused run asked (D109). Send "
        "it with the same thread_id and question. The empty text skips the "
        "question. Leave it out on a normal message.",
    )
    mode: Literal["quick", "normal", "deep"] = Field(
        default="normal",
        description="How much work the question may cost. quick: one look at the code, "
        "about a minute. normal: the agent also follows the code step by step and "
        "opens what it needs, about three minutes. deep: it reads more and goes on "
        "after a round without news, up to ten minutes.",
    )


class CitationReport(BaseModel):
    written: int = Field(description="Citations the model wrote.")
    resolved: int = Field(description="Citations that point at real lines.")
    resolved_list: list[CitationOut] = Field(default_factory=list)


class CompareResponse(BaseModel):
    kind: Literal["answer"] = "answer"
    answer: str
    model: str = Field(description="Model that actually answered.")
    tier: int = Field(description="Its position in the chain.")
    finish_reason: str = Field(description="STOP is complete; MAX_TOKENS is cut.")
    attempts: list[AttemptOut] = Field(
        default_factory=list, description="Tiers that failed before this one."
    )
    chunks: dict[str, SideChunks]
    citations: CitationReport
    thread_id: str = Field(description="Send this back to continue the chat.")
    reused: list[str] = Field(
        default_factory=list,
        description="Results read from an earlier analysis of the same files "
        "(claims, comparisons, bug checks), not made again (D104).",
    )


class QuestionResponse(BaseModel):
    """The run is paused and the person is asked one question (D109).

    Send the same request again with `reply` set to the answer, or to the empty
    text to skip, and the same `thread_id`.
    """

    kind: Literal["question"] = "question"
    question: str
    thread_id: str = Field(description="Send this back with the reply.")


class ErrorBody(BaseModel):
    code: str = Field(description="Stable, machine-readable identifier.")
    message: str = Field(description="Safe explanation for a human.")
    request_id: str = Field(description="Correlates this reply with the logs.")
    attempts: list[AttemptOut] = Field(
        default_factory=list, description="Only present when the chain failed."
    )


class ErrorEnvelope(BaseModel):
    error: ErrorBody


class HealthResponse(BaseModel):
    status: str
    version: str
    providers_configured: int = Field(
        description="Chain tiers whose API key is present in the environment."
    )


class RootResponse(BaseModel):
    name: str
    version: str
    docs: str


class IngestResponse(BaseModel):
    artifact_id: str = Field(description="Use this in /compare. Stable per file.")
    name: str
    side: str = Field(description="A is the reference, B is the subject.")
    chunks: int = Field(
        description="Parts stored. This is the '42 chunks' the UI shows."
    )
    embedding_model: str = Field(
        description="Every later query MUST be embedded with this same model."
    )
    ingest_minutes: float = Field(
        description=(
            "Estimate for the whole INGEST - chunk, embed and write - which is "
            "what the caller waits through. NOT the time to get an answer: a "
            "report is another 2-8 minutes on top, measured."
        )
    )
    slow: bool = Field(
        description="True when the caller should have warned the user first."
    )
