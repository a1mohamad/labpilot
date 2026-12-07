"""Ingest twice, then ask - over real HTTP, against a real database.

THE ONE LEVEL NOTHING ELSE COVERS. Every other test holds one seam still:
test_artifacts.py fakes the store, test_ask.py writes rows by hand and skips
the API, test_api_over_the_chain.py stubs the store to exercise the chain.
Nothing runs POST /artifacts and POST /compare against each other, which is
the entire shape slice 7 exists to produce:

    once      POST /artifacts   a file   ->  an id
    per turn  POST /compare     two ids  ->  a report

Real: HTTP, chunking, embedding calls, Postgres, the stuff/search decision,
selection, the prompt, and citation resolution. Faked: only the two things
that cost money - the embedder and the model.
"""

from __future__ import annotations

import contextlib

import pytest
from fastapi.testclient import TestClient

from labpilot.agent.gate_schema import GATE_TOOL_NAME
from labpilot.agent.plan_schema import PLAN_TOOL_NAME
from labpilot.api import ApiConfig, app, get_client, ingestion, searching
from labpilot.embed import MAX_BATCH_SIZE
from labpilot.embed.contracts import EmbeddingBatch
from labpilot.llm import AllFreeTiersExhausted, LLMResult
from labpilot.prompts import (
    FOLLOW_UP_MAX_TOKENS,
    SUMMARY_MAX_TOKENS,
    SUMMARY_PART_MAX_TOKENS,
)

pytestmark = pytest.mark.database

PAPER = b"# Method\n\nWe add two numbers and report the sum.\n"

# TWO functions, each long enough to become its own chunk, so the cited line
# does NOT sit on line 1. A one-chunk fixture cannot tell a correct start_line
# from a lost one, because both resolve to the same place - measured, by a
# mutation that forced start_line=1 and broke nothing at all.
CODE = (
    "def normalise(values, offset):\n"
    + "".join(f"    values[{n}] = values[{n}] * 31 + offset\n" for n in range(25))
    + "    return values\n\n\n"
    "def add(x, y):\n"
    + "".join(f"    scratch_{n} = x * {n} + y\n" for n in range(25))
    + "    return x + y\n"
).encode("utf-8")

# `return x + y` is the LAST line of the SECOND chunk, at line 56 of the file.
CITED_LINE = 56
ANSWER = 'B adds the two arguments [B-1 "return x + y"].'


class CountingEmbedder:
    """Counts what it was asked to embed, split by task.

    That split is the whole claim of the ingest/ask split: a DOCUMENT embed is
    the expensive one and must happen once per artifact, ever. A QUERY embed is
    ~20 tokens and may happen per turn.
    """

    name, model, dim = "Counting", "fake-embed", 3

    max_batch_size = MAX_BATCH_SIZE
    pace = None

    def __init__(self) -> None:
        self.documents = 0
        self.queries = 0

    def embed(self, texts, *, task: str = "document"):
        if task == "query":
            self.queries += len(texts)
        else:
            self.documents += len(texts)

        return EmbeddingBatch(
            vectors=tuple((1.0, 0.0, float(i)) for i, _ in enumerate(texts)),
            model=self.model,
            dim=self.dim,
            prompt_tokens=0,
        )


# What the planner's tool call returns: a plan with one query of its own.
PLAN = {"steps": [], "queries": [{"side": "B", "text": "weights"}]}


class FakeClient:
    """Answers each tool by its name (the planner with PLAN, the gate with a
    real verdict) and the report with ANSWER, and keeps the kinds of call apart
    so `prompts` holds the report prompts only."""

    def __init__(self) -> None:
        self.prompts: list[str] = []
        self.planner_prompts: list[str] = []
        self.gate_prompts: list[str] = []
        self.summary_prompts: list[str] = []

    def generate(
        self, prompt: str, *, max_tokens: int = 0, tool=None, problem_with=None
    ) -> LLMResult:
        if tool is not None and tool.name == GATE_TOOL_NAME:
            self.gate_prompts.append(prompt)
            return LLMResult(
                text="a verdict",
                model="fake-model",
                tier=1,
                finish_reason="STOP",
                arguments={"verdict": "PARTIAL", "reason": "the same work"},
            )
        if tool is not None:
            if tool.name != PLAN_TOOL_NAME:
                # The finders' own tools (claims, audit, hunts, checklists): no
                # tier answers them, so each finder takes its fail-open path on
                # purpose, as it would in a real outage.
                raise AllFreeTiersExhausted(())
            self.planner_prompts.append(prompt)
            return LLMResult(
                text="a plan",
                model="fake-model",
                tier=1,
                finish_reason="STOP",
                arguments=PLAN,
            )
        if max_tokens in (SUMMARY_MAX_TOKENS, SUMMARY_PART_MAX_TOKENS):
            self.summary_prompts.append(prompt)
            return LLMResult(
                text="a summary", model="fake-model", tier=1, finish_reason="STOP"
            )
        self.prompts.append(prompt)
        return LLMResult(text=ANSWER, model="fake-model", tier=1, finish_reason="STOP")


@pytest.fixture
def embedder(db, chat_tables, monkeypatch) -> CountingEmbedder:
    counting = CountingEmbedder()
    monkeypatch.setattr(ingestion, "_pick_embedder", lambda **kw: (counting, 0.1))
    monkeypatch.setattr(searching, "MIGRATION", (counting,))

    # Both routes open their own connection. They must land in the TEST
    # schema, not the real one - the fixture connection already carries the
    # search path as a startup option.
    held = contextlib.nullcontext(db)
    monkeypatch.setattr("labpilot.api.routers.artifacts.connect", lambda *a, **k: held)
    monkeypatch.setattr("labpilot.api.routers.compare.connect", lambda *a, **k: held)
    return counting


@pytest.fixture
def llm() -> FakeClient:
    return FakeClient()


@pytest.fixture
def api(llm, monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key-not-real")
    app.dependency_overrides[get_client] = lambda: llm
    with TestClient(app) as running:
        yield running
    app.dependency_overrides.clear()


def ingest(api, name: str, raw: bytes, side: str) -> str:
    response = api.post(
        f"{ApiConfig.PREFIX}/artifacts",
        data={"side": side},
        files={"file": (name, raw, "text/plain")},
    )
    assert response.status_code == 201, response.text
    return response.json()["artifact_id"]


def test_two_uploads_then_a_question_produces_a_cited_answer(api, embedder, llm):
    """The walking skeleton of Option 2, end to end.

    The citation is the part that matters. The model gives a POINTER; we read
    the line back from OUR copy - and that copy has now been through Postgres
    and come back. If the store dropped a header, shifted a start_line, or
    reordered the chunks, the quote would still be found in the text and would
    resolve to the WRONG line, confidently and with nothing raising.
    """
    a_id = ingest(api, "paper.md", PAPER, "A")
    b_id = ingest(api, "train.py", CODE, "B")

    assert a_id.startswith("A-") and b_id.startswith("B-")

    response = api.post(
        f"{ApiConfig.PREFIX}/compare",
        json={"a": a_id, "b": b_id, "question": "why do the results diverge?"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["answer"] == ANSWER
    # The pair is small, so it was stuffed. Both summaries still reached the
    # report: one call for each side, written into the prompt of the answer.
    assert len(llm.summary_prompts) == 2
    assert "SUMMARY OF SIDE A\n\na summary" in llm.prompts[-1]
    assert "SUMMARY OF SIDE B\n\na summary" in llm.prompts[-1]
    assert body["chunks"]["A"]["total"] >= 1
    assert body["chunks"]["B"]["total"] >= 1

    cited = body["citations"]["resolved_list"]
    assert body["citations"]["written"] == 1
    assert len(cited) == 1
    assert cited[0]["source"] == "train.py"
    assert cited[0]["line"] == CITED_LINE
    assert cited[0]["text"] == "    return x + y"
    assert cited[0]["unique"] is True


def test_a_question_with_no_file_is_answered_over_http(api, embedder, llm):
    """Slice 6: the door takes no id at all, and nothing is read or embedded."""
    response = api.post(
        f"{ApiConfig.PREFIX}/compare", json={"question": "explain gradient clipping"}
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["answer"] == ANSWER
    assert body["chunks"] == {}
    assert body["thread_id"]
    assert len(llm.prompts) == 1
    assert "No file was given with this question" in llm.prompts[0]
    assert llm.planner_prompts == []
    assert llm.summary_prompts == []
    assert embedder.documents == 0
    assert embedder.queries == 0


@pytest.mark.parametrize("slot", ["a", "b"])
def test_one_stored_file_is_enough_over_http_in_either_slot(api, embedder, llm, slot):
    """One subject, asked about alone, with its citation resolved from the rows.

    Sending it in slot `a` is the case that used to search a side A that did not
    exist, so both slots are run.
    """
    b_id = ingest(api, "train.py", CODE, "B")

    response = api.post(
        f"{ApiConfig.PREFIX}/compare",
        json={slot: b_id, "question": "what does add do?"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert list(body["chunks"]) == ["B"]
    assert len(llm.summary_prompts) == 1
    assert "Write ANSWER, then PROBLEMS now." in llm.prompts[-1]
    assert body["citations"]["resolved_list"][0]["line"] == CITED_LINE


def a_repository_sized_file(routines: int) -> bytes:
    """Big enough that the pair cannot be stuffed, so retrieval really runs."""
    body = "\n".join(f"    step_{n} = compute({n}) * 31 + offset" for n in range(20))
    return "\n\n".join(
        f"def routine_{index}(offset):\n{body}\n    return step_0\n"
        for index in range(routines)
    ).encode("utf-8")


def test_a_second_question_searches_the_stored_corpus_and_never_re_ingests(
    api, embedder, llm
):
    """THE REASON THE ENDPOINT WAS SPLIT IN TWO, on the expensive branch.

    Under the old single endpoint every question re-uploaded, re-chunked and
    re-embedded both sides - about fifteen minutes per question for a
    FastAPI-sized repository. So the claim is not "it is faster", it is "the
    expensive work happens once", and the honest way to check that is to count
    DOCUMENT embeds and watch them stop while QUERY embeds carry on.

    This is also the only place the search branch runs end to end over HTTP:
    too large to stuff, so measure -> embed the question -> search per side ->
    gate -> rerank -> select -> prompt, against real rows.
    """
    a_id = ingest(api, "paper.md", PAPER, "A")
    b_id = ingest(api, "train.py", a_repository_sized_file(120), "B")

    ingested = embedder.documents
    assert ingested > 50, "the fixture must be large enough to need retrieval"
    assert embedder.queries == 0, "ingest embeds documents, never queries"

    for question in ("why do they diverge?", "what should I run next?"):
        response = api.post(
            f"{ApiConfig.PREFIX}/compare",
            json={"a": a_id, "b": b_id, "question": question},
        )
        assert response.status_code == 200, response.text

    assert embedder.documents == ingested, (
        "asking a question must never re-embed the corpus"
    )
    # One query embed per SEARCH: the question on each side (2) plus the one
    # query the fake planner writes (1). The artifacts may hold two different
    # embedders, so every search embeds its text in its own side's space.
    searches_per_question = 2 + 1
    assert embedder.queries == 2 * searches_per_question

    sent = response.json()["chunks"]["B"]
    assert sent["sent"] < sent["total"], "a large side must really be retrieved from"
    assert "NOT searched" in llm.prompts[-1], (
        "a partial side must SAY it is partial, or the model reads a handful "
        "of chunks as the whole file"
    )
    # The searched path reaches the same `respond` node, so the summaries are
    # in the prompt here too.
    assert "SUMMARY OF SIDE A\n\na summary" in llm.prompts[-1]
    assert "SUMMARY OF SIDE B\n\na summary" in llm.prompts[-1]


def gate_says(llm, monkeypatch, verdicts):
    """The gate answers with these verdicts, one for each REAL call.

    The follow-up rewrite gives the question back, and every other call goes to
    the FakeClient. `asked` counts the gate calls and keeps the rewrite prompts.
    """
    plain = llm.generate
    asked = {"gate": 0, "rewrites": []}

    def generate(prompt, *, max_tokens=0, tool=None, problem_with=None):
        if tool is not None and tool.name == "judge_correspondence":
            asked["gate"] += 1
            return LLMResult(
                text="",
                model="fake-model",
                tier=1,
                finish_reason="STOP",
                arguments={"verdict": next(verdicts), "reason": "two works"},
            )
        if tool is None and max_tokens == FOLLOW_UP_MAX_TOKENS:
            asked["rewrites"].append(prompt)
            return LLMResult(
                text="why do the results diverge?",
                model="fake-model",
                tier=1,
                finish_reason="STOP",
            )
        return plain(
            prompt, max_tokens=max_tokens, tool=tool, problem_with=problem_with
        )

    monkeypatch.setattr(llm, "generate", generate)
    return asked


def test_a_halt_reaches_the_page_and_the_same_pair_halts_again_from_the_saved_verdict(
    api, embedder, llm, monkeypatch
):
    """Slice 8 over HTTP, with the real saver between the two messages (D110).

    The first message halts: the reply says who answered (no model), reads no
    side and cites nothing. The verdict is saved for the pair, so the second
    message of the same chat reads it, halts again and asks the gate nothing.
    Its follow-up rewrite reads the halt text as the last answer.
    """
    asked = gate_says(llm, monkeypatch, iter(["NONE"]))
    a_id = ingest(api, "paper.md", PAPER, "A")
    b_id = ingest(api, "train.py", CODE, "B")
    ask = {"a": a_id, "b": b_id, "question": "why do the results diverge?"}

    first = api.post(f"{ApiConfig.PREFIX}/compare", json=ask)

    assert first.status_code == 200, first.text
    halted = first.json()
    assert halted["model"] == "correspondence gate"
    assert halted["tier"] == 0
    assert halted["finish_reason"] == "stop"
    assert halted["chunks"] == {}
    assert halted["citations"]["written"] == 0
    assert "I did not compare these two" in halted["answer"]
    assert llm.prompts == []

    second = api.post(
        f"{ApiConfig.PREFIX}/compare",
        json={**ask, "thread_id": halted["thread_id"]},
    )

    assert second.status_code == 200, second.text
    again = second.json()
    assert again["model"] == "correspondence gate"
    assert "I did not compare these two" in again["answer"]
    assert llm.prompts == []
    assert asked["gate"] == 1
    [rewrite] = asked["rewrites"]
    assert "I did not compare these two" in rewrite


def test_an_old_none_in_the_chat_never_decides_a_message_with_one_file(
    api, embedder, llm, monkeypatch
):
    """The saved chat still holds the NONE of the first message. A later message
    with only one file has nothing to compare, so the gate writes no verdict and
    the question is answered."""
    asked = gate_says(llm, monkeypatch, iter(["NONE"]))
    a_id = ingest(api, "paper.md", PAPER, "A")
    b_id = ingest(api, "train.py", CODE, "B")
    ask = {"a": a_id, "b": b_id, "question": "why do the results diverge?"}

    halted = api.post(f"{ApiConfig.PREFIX}/compare", json=ask).json()
    assert halted["model"] == "correspondence gate"

    second = api.post(
        f"{ApiConfig.PREFIX}/compare",
        json={
            "a": a_id,
            "question": "what does the paper say?",
            "thread_id": halted["thread_id"],
        },
    )

    assert second.status_code == 200, second.text
    answered = second.json()
    assert answered["model"] != "correspondence gate"
    assert answered["answer"] == ANSWER
    assert set(answered["chunks"]) == {"A"}
    assert asked["gate"] == 1
