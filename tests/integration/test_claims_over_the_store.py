"""The claims of a paper, from stored rows to the question that reads them.

The unit tests give the extractor a fake client and fake rows. So nothing proved the
joins: the rows in Postgres read back in order, the number the model writes turned into
the place of a stored part, the quote looked up in the part the model named, and a wrong
number sent on to the next tier.

`database` marked and free: the real provider code runs with `responses` in place of the
provider, and whole questions run with a prepared model.
"""

from __future__ import annotations

import json

import pytest
import responses

from labpilot.agent import ClaimsError
from labpilot.api import asking
from labpilot.api.checkpoints import open_saver
from labpilot.api.claims import make_claims_extractor
from labpilot.llm import GeminiProvider, LLMClient
from labpilot.store import ArtifactRecord, ChunkRecord, write_artifact
from tests.fakes import investigator

pytestmark = pytest.mark.database

MODEL = "codestral-embed"
V = (1.0, 0.0, 0.0)
BASE = "https://provider.test/v1beta/models"
QUESTION = "Why do the results differ?"

MESH = "[paper.md · 3 Method · lines 1-9]"
STEP = "[paper.md · 4 Setup · lines 10-19]"
SOLVER_MESH = "[solver.py · lines 1-9]"
SOLVER_STEP = "[solver.py · lines 10-19]"


def row(index, header, text, source):
    return ChunkRecord(
        chunk_index=index,
        text=text,
        header=header,
        source=source,
        start_line=index * 10 + 1,
        end_line=index * 10 + 9,
        vector=V,
    )


def store(db, *, reverse=False):
    paper = [
        row(0, MESH, "The mesh has 200 cells.", "paper.md"),
        row(1, STEP, "The time step is 0.01 s.", "paper.md"),
    ]
    code = [
        row(0, SOLVER_MESH, "mesh = 200", "solver.py"),
        row(1, SOLVER_STEP, "dt = 0.05", "solver.py"),
    ]
    for side, name, rows in (("A", "paper.md", paper), ("B", "solver.py", code)):
        write_artifact(
            db,
            ArtifactRecord(
                id=f"{side}-claims",
                name=name,
                side=side,
                embedding_model=MODEL,
                dim=3,
            ),
            rows[::-1] if reverse else rows,
        )
    return "A-claims", "B-claims"


def provider(model, tier, *, pool):
    return GeminiProvider(
        name=f"Tier {tier}",
        tier=tier,
        url=BASE,
        model=model,
        api_key_env="TEST_API_KEY",
        quota_pool=pool,
        context_window=1_000_000,
        max_output_tokens=64_000,
    )


def url(model):
    return f"{BASE}/{model}:streamGenerateContent?alt=sse"


def called(arguments, model="one"):
    return {
        "modelVersion": model,
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"functionCall": {"name": "list_claims", "args": arguments}}
                    ]
                },
                "finishReason": "STOP",
            }
        ],
        "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5},
    }


def claim(part, quote="The time step is 0.01 s"):
    return {"text": "the time step is 0.01 s", "part": part, "quote": quote}


@pytest.fixture(autouse=True)
def quiet(monkeypatch):
    monkeypatch.setenv("TEST_API_KEY", "secret-key")
    monkeypatch.setattr("labpilot.llm.chain.time.sleep", lambda _seconds: None)


def prompt_of(call):
    return json.loads(call.request.body)["contents"][0]["parts"][0]["text"]


@responses.activate
def test_the_number_the_model_writes_becomes_the_stored_header_of_that_part(db):
    a, _ = store(db)
    responses.post(url("one"), json=called({"claims": [claim(1)]}))
    extract = make_claims_extractor(
        db, LLMClient(chain=(provider("one", 1, pool="P1"),))
    )

    [found] = extract(a)

    assert found.source == STEP
    assert found.quote == "The time step is 0.01 s"
    sent = prompt_of(responses.calls[0])
    first = f"[part 0]\n{MESH}\nThe mesh has 200 cells."
    second = f"[part 1]\n{STEP}\nThe time step is 0.01 s."
    assert first in sent and second in sent
    assert sent.index(first) < sent.index(second)


@responses.activate
def test_the_parts_are_numbered_in_chunk_order_whatever_order_they_were_stored_in(db):
    a, _ = store(db, reverse=True)
    responses.post(url("one"), json=called({"claims": [claim(1)]}))
    extract = make_claims_extractor(
        db, LLMClient(chain=(provider("one", 1, pool="P1"),))
    )

    [found] = extract(a)

    assert found.source == STEP


@responses.activate
def test_the_request_carries_the_claims_tool_with_a_quote_for_every_claim(db):
    a, _ = store(db)
    responses.post(url("one"), json=called({"claims": [claim(1)]}))

    make_claims_extractor(db, LLMClient(chain=(provider("one", 1, pool="P1"),)))(a)

    tools = json.loads(responses.calls[0].request.body)["tools"]
    declaration = tools[0]["functionDeclarations"][0]
    item = declaration["parameters"]["properties"]["claims"]["items"]
    assert declaration["name"] == "list_claims"
    assert item["required"] == ["text", "part", "quote"]


@responses.activate
def test_a_part_number_that_does_not_exist_is_tried_again_on_the_next_tier(db):
    a, _ = store(db)
    responses.post(url("one"), json=called({"claims": [claim(9)]}))
    responses.post(url("two"), json=called({"claims": [claim(1)]}, "two"))
    client = LLMClient(
        chain=(provider("one", 1, pool="P1"), provider("two", 2, pool="P2"))
    )

    [found] = make_claims_extractor(db, client)(a)

    assert found.source == STEP
    assert [call.request.url for call in responses.calls] == [url("one"), url("two")]
    assert prompt_of(responses.calls[0]) == prompt_of(responses.calls[1])


@responses.activate
def test_a_quote_that_is_not_in_the_stored_part_is_tried_again_on_the_next_tier(db):
    a, _ = store(db)
    made_up = claim(1, "The time step is 0.5 s")
    responses.post(url("one"), json=called({"claims": [made_up]}))
    responses.post(url("two"), json=called({"claims": [claim(1)]}, "two"))
    client = LLMClient(
        chain=(provider("one", 1, pool="P1"), provider("two", 2, pool="P2"))
    )

    [found] = make_claims_extractor(db, client)(a)

    assert found.quote == "The time step is 0.01 s"
    assert len(responses.calls) == 2


@responses.activate
def test_when_every_tier_makes_up_its_quotes_there_are_no_claims(db):
    a, _ = store(db)
    made_up = claim(1, "it was never said")
    responses.post(url("one"), json=called({"claims": [made_up]}))
    extract = make_claims_extractor(
        db, LLMClient(chain=(provider("one", 1, pool="P1"),))
    )

    with pytest.raises(ClaimsError):
        extract(a)


# ---- the claims in a whole question: they stand in the map of the paper


def ask(db, client, **given):
    a, b = store(db)
    return asking.ask(db, a, b, question=QUESTION, client=client, **given)


CLAIMS = {"claims": [claim(1)]}


def test_the_claims_of_a_paper_stand_in_its_map_where_their_quote_is(db):
    # The rewrite of the question sees what the paper says, and where (D167).
    client = investigator(list_claims=CLAIMS)
    ask(db, client)
    (rewrite,) = client.prompts_of("write_question")
    assert "the time step is 0.01 s" in rewrite and "paper.md" in rewrite


def test_a_verdict_of_none_answers_without_any_check_and_the_chat_is_saved(
    db, chat_tables
):
    client = investigator(
        list_claims=CLAIMS,
        judge_correspondence={"verdict": "NONE", "reason": "two different things"},
    )
    out = ask(db, client, thread_id="chat-halt")
    assert out.result.model == "correspondence gate"
    assert "I did not compare these two" in out.result.text
    assert "two different things" in out.result.text
    assert client.prompts_of("list_differences") == []
    assert out.chunks == () and out.prompt == ""
    config = {"configurable": {"thread_id": "chat-halt"}}
    values = open_saver(db).get_tuple(config).checkpoint["channel_values"]
    assert values["correspondence"].verdict == "NONE"
