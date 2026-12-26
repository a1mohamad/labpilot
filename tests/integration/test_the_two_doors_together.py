"""Ingest twice, then ask - over real HTTP, against a real database.

THE ONE LEVEL NOTHING ELSE COVERS. Every other test holds one seam still:
test_artifacts.py fakes the store, test_ask.py writes rows by hand and skips
the API, test_api_over_the_chain.py stubs the store to exercise the chain.
Nothing runs POST /artifacts and POST /compare against each other, which is
the shape of the product:

    once      POST /artifacts   a file   ->  an id
    per turn  POST /compare     two ids  ->  a report

Real: HTTP, chunking, embedding calls, Postgres, the graph with its tools, the
prompts, and the citations. Faked: only the two things
that cost money - the embedder and the model.
"""

from __future__ import annotations

import contextlib

import pytest
from fastapi.testclient import TestClient

from labpilot.agent import first_round
from labpilot.api import (
    ApiConfig,
    app,
    asking,
    get_client,
    ingestion,
    side_search,
)
from labpilot.embed import MAX_BATCH_SIZE
from labpilot.embed.contracts import EmbeddingBatch
from tests.fakes import LAST_TURN, NEED, FakeModel, investigator, one_reading_fails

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

# `return x + y` is the last line of the file, line 56.
CITED_LINE = 56
ANSWER = 'B adds the two arguments [B-0 "return x + y"].'
ADDS = {
    "a_piece": 1,
    "a_line": "We add two numbers and report the sum.",
    "b_piece": 1,
    "b_line": "return x + y",
    "what": "the sum",
    "how": "it is the same sum",
    "effect": "changes nothing",
}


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


@pytest.fixture
def embedder(db, chat_tables, monkeypatch) -> CountingEmbedder:
    counting = CountingEmbedder()
    monkeypatch.setattr(ingestion, "_pick_embedder", lambda **kw: (counting, 0.1))
    monkeypatch.setattr(side_search, "MIGRATION", (counting,))
    monkeypatch.setattr(asking, "rank", None)  # the order of the search, no network

    # Both routes open their own connection. They must land in the TEST
    # schema, not the real one - the fixture connection already carries the
    # search path as a startup option.
    held = contextlib.nullcontext(db)
    monkeypatch.setattr("labpilot.api.routers.artifacts.connect", lambda *a, **k: held)
    monkeypatch.setattr("labpilot.api.routers.compare.connect", lambda *a, **k: held)
    return counting


@pytest.fixture
def llm() -> FakeModel:
    def written(prompt: str) -> str:
        return "a summary" if "WHAT IT IS" in prompt else ANSWER

    return investigator(
        text=written, list_differences={"differences": [ADDS]}, take_turn=LAST_TURN
    )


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
    llm.tools["list_differences"] = one_reading_fails(ADDS)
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
    # The upload made both summaries (D110), so the agent reads them in its turn.
    (turn,) = llm.prompts_of("take_turn")
    assert "What A is:" in turn and "What B is:" in turn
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
    assert body["chunks"] == {} and body["thread_id"]
    assert [tool for tool, _ in llm.prompts][-1] == ""
    assert llm.prompts_of("take_turn") == llm.prompts_of("list_differences") == []
    assert (embedder.documents, embedder.queries) == (0, 0)


@pytest.mark.parametrize("slot", ["a", "b"])
def test_one_stored_file_is_enough_over_http_in_either_slot(api, embedder, llm, slot):
    """One subject, asked about alone, with its citation resolved from the rows.

    Sending it in slot `a` is the case that used to search a side A that did not
    exist, so both slots are run.
    """
    b_id = ingest(api, "train.py", CODE, "B")
    llm.tools["decide_need"] = {**NEED, "about": "B", "wants": "check"}

    response = api.post(
        f"{ApiConfig.PREFIX}/compare",
        json={slot: b_id, "question": "what does add do?"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert list(body["chunks"]) == ["B"]
    assert llm.prompts_of("list_suspects") == []  # a fact: nobody asked for bugs
    assert body["citations"]["resolved_list"][0]["line"] == CITED_LINE


def a_long_file(routines: int) -> bytes:
    body = "\n".join(f"    step_{n} = compute({n}) * 31 + offset" for n in range(20))
    return "\n\n".join(
        f"def routine_{index}(offset):\n{body}\n    return step_0\n"
        for index in range(routines)
    ).encode("utf-8")


def test_a_second_question_searches_the_stored_work_and_never_embeds_it_again(
    api, embedder, llm, monkeypatch
):
    """THE REASON THE ENDPOINT WAS SPLIT IN TWO. Under the old single endpoint every
    question embedded both sides again, about fifteen minutes for a big repository. So
    the claim is "the expensive work happens once", and the honest check is to count:
    DOCUMENT embeds stop after the upload, QUERY embeds carry on.
    """
    monkeypatch.setattr(first_round, "WHOLE_TOKENS", 1_000)
    monkeypatch.setattr(first_round, "READ_WHOLE_TOKENS", 1_000)
    monkeypatch.setattr("labpilot.api.best_places.BEST_TOKENS", 1_000)
    a_id = ingest(api, "paper.md", PAPER, "A")
    b_id = ingest(api, "train.py", a_long_file(20), "B")
    ingested = embedder.documents
    assert ingested > 10 and embedder.queries == 0
    places = {"guesses": ["the offset"], "b_places": ["train.py"], "a_places": []}
    llm.tools["choose_places"] = {**places, "searches": []}

    for question in ("why do they diverge?", "what should I run next?"):
        response = api.post(
            f"{ApiConfig.PREFIX}/compare",
            json={"a": a_id, "b": b_id, "question": question},
        )
        assert response.status_code == 200, response.text

    assert embedder.documents == ingested, "a question must never embed a work again"
    assert embedder.queries == 2 * 2, "one query for each side of each question"
    sent = response.json()["chunks"]["B"]
    assert 0 < sent["sent"] < sent["total"], "a big side is read in part"


NOT_THE_SAME = {"verdict": "NONE", "reason": "two works"}


def test_a_halt_reaches_the_page_and_the_same_pair_halts_again_from_the_saved_verdict(
    api, embedder, llm
):
    """Slice 8 over HTTP, with the real saver between the two messages (D110).

    The first message halts: the reply says who answered (no model), reads no
    side and cites nothing. The verdict is saved for the pair, so the second
    message of the same chat reads it, halts again and asks the gate nothing.
    Its follow-up rewrite reads the halt text as the last answer.
    """
    llm.tools["judge_correspondence"] = NOT_THE_SAME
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
    assert llm.prompts_of("list_differences") == []

    second = api.post(
        f"{ApiConfig.PREFIX}/compare",
        json={**ask, "thread_id": halted["thread_id"]},
    )

    assert second.status_code == 200, second.text
    again = second.json()
    assert again["model"] == "correspondence gate"
    assert "I did not compare these two" in again["answer"]
    assert llm.prompts_of("list_differences") == []
    assert len(llm.prompts_of("judge_correspondence")) == 1
    assert "I did not compare these two" in llm.prompts_of("write_question")[-1]


def test_an_old_none_in_the_chat_never_decides_a_message_with_one_file(
    api, embedder, llm
):
    """The saved chat still holds the NONE of the first message. A later message
    with only one file has nothing to compare, so the gate writes no verdict and
    the question is answered."""
    llm.tools["judge_correspondence"] = NOT_THE_SAME
    a_id = ingest(api, "paper.md", PAPER, "A")
    b_id = ingest(api, "train.py", CODE, "B")
    ask = {"a": a_id, "b": b_id, "question": "why do the results diverge?"}

    halted = api.post(f"{ApiConfig.PREFIX}/compare", json=ask).json()
    assert halted["model"] == "correspondence gate"
    llm.tools["decide_need"] = {**NEED, "about": "A", "wants": "explain"}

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
    assert len(llm.prompts_of("judge_correspondence")) == 1
