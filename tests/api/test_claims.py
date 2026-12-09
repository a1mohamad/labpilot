import threading

import psycopg
import pytest

from labpilot.agent import RESULT, Claim, ClaimsError
from labpilot.api import claims, file_parts
from labpilot.api.errors import UnknownArtifactId
from labpilot.llm import AllFreeTiersExhausted, LLMResult
from labpilot.prompts import (
    CLAIMS_BUDGET,
    CLAIMS_KEEP,
    CLAIMS_MAX_TOKENS,
    CLAIMS_RANK_MAX_TOKENS,
)
from labpilot.store import StoredChunk, UnknownArtifact

GOOD = {
    "claims": [
        {"text": "the time step is 0.01 s", "part": 1, "quote": "time step is 0.01 s"},
        {"text": "the mesh has 200 cells", "part": 0, "quote": "mesh has 200 cells"},
    ]
}


def chunk(index, text, *, header=None):
    return StoredChunk(
        chunk_index=index,
        text=text,
        header=f"[paper.md · part {index}]" if header is None else header,
        source="paper.md",
        start_line=1,
        end_line=2,
    )


class FakeClient:
    def __init__(self, arguments=None, error=None, answers=None):
        self.arguments = arguments
        self.error = error
        self.answers = answers
        self.calls = []
        self.hooks = []
        self.lock = threading.Lock()

    def generate(self, prompt, *, max_tokens, tool=None, problem_with=None):
        with self.lock:
            self.calls.append((prompt, max_tokens, tool))
            self.hooks.append(problem_with)
        if self.answers is not None:
            arguments = self.answers(prompt)
            if isinstance(arguments, Exception):
                raise arguments
        elif self.error:
            raise self.error
        else:
            arguments = self.arguments
        return LLMResult(text="{}", model="fake-model", tier=1, arguments=arguments)


def make(monkeypatch, client, *, chunks=(), error=None):
    def fake_read(conn, artifact_id):
        if error:
            raise error
        return tuple(chunks)

    monkeypatch.setattr(file_parts, "read_chunks", fake_read)
    return claims.make_claims_extractor(object(), client)


TWO_PARTS = [
    chunk(0, "The mesh has 200 cells."),
    chunk(1, "The time step is 0.01 s."),
]


def test_the_claims_get_the_place_of_the_part_the_model_named(monkeypatch):
    extract = make(monkeypatch, FakeClient(GOOD), chunks=TWO_PARTS)

    assert extract("A-1") == (
        Claim("the time step is 0.01 s", "[paper.md · part 1]", "time step is 0.01 s"),
        Claim("the mesh has 200 cells", "[paper.md · part 0]", "mesh has 200 cells"),
    )


def test_a_part_without_a_header_gets_the_name_of_its_file(monkeypatch):
    parts = [chunk(0, "The mesh has 200 cells.", header="")]
    arguments = {
        "claims": [
            {"text": "the mesh has 200 cells", "part": 0, "quote": "mesh has 200"}
        ]
    }

    result = make(monkeypatch, FakeClient(arguments), chunks=parts)("A-1")

    assert result[0].source == "paper.md"


def test_the_model_gets_the_numbered_parts_and_the_tool_and_no_question(monkeypatch):
    client = FakeClient(GOOD)

    make(monkeypatch, client, chunks=TWO_PARTS)("A-1")

    prompt, max_tokens, tool = client.calls[0]
    assert "[part 0]" in prompt and "The mesh has 200 cells." in prompt
    assert "[part 1]" in prompt and "The time step is 0.01 s." in prompt
    assert "QUESTION" not in prompt
    assert max_tokens == CLAIMS_MAX_TOKENS
    assert tool.name == "list_claims"


def test_a_wrong_answer_is_sent_back_so_the_next_tier_writes_a_new_one(monkeypatch):
    client = FakeClient(GOOD)
    make(monkeypatch, client, chunks=TWO_PARTS)("A-1")
    problem_with = client.hooks[0]

    def result(arguments):
        return LLMResult(text="{}", model="m", tier=1, arguments=arguments)

    def one(part, quote):
        return {"claims": [{"text": "x", "part": part, "quote": quote}]}

    assert problem_with(result(GOOD)) is None
    assert problem_with(result(None)) == "the answer has no arguments"
    assert "part 5" in problem_with(result(one(5, "mesh")))
    assert "quote" in problem_with(result(one(0, "it was never said")))


def test_an_unknown_artifact_becomes_the_api_error(monkeypatch):
    extract = make(monkeypatch, FakeClient(GOOD), error=UnknownArtifact("none"))

    with pytest.raises(UnknownArtifactId):
        extract("A-missing")


def test_when_every_tier_fails_the_claims_error_says_so(monkeypatch):
    client = FakeClient(error=AllFreeTiersExhausted(()))

    with pytest.raises(ClaimsError, match="no tier"):
        make(monkeypatch, client, chunks=TWO_PARTS)("A-1")


def test_an_answer_with_no_arguments_is_a_claims_error(monkeypatch):
    with pytest.raises(ClaimsError, match="no tier"):
        make(monkeypatch, FakeClient(None), chunks=TWO_PARTS)("A-1")


def test_a_reference_that_does_not_fit_is_refused_before_any_call(monkeypatch):
    client = FakeClient(GOOD)
    half = "x" * (3 * CLAIMS_BUDGET // 2 + 3)
    big = [chunk(0, half), chunk(1, half)]

    with pytest.raises(ClaimsError, match="too big"):
        make(monkeypatch, client, chunks=big)("A-1")

    assert client.calls == []


def test_a_reference_with_no_parts_is_refused_before_any_call(monkeypatch):
    client = FakeClient(GOOD)

    with pytest.raises(ClaimsError, match="no parts"):
        make(monkeypatch, client, chunks=())("A-1")

    assert client.calls == []


# Two groups: 18 parts of about 240 tokens each make two groups (parts 0-9 and
# 10-17), and the part numbers in each prompt restart at 0.
EIGHTEEN = [chunk(n, f"knob {n} is {n}0 units. " + "y" * 660) for n in range(18)]


def answer_for_group(prompt):
    first = int(prompt.split("knob ", 1)[1].split(" ", 1)[0])
    return {
        "claims": [
            {
                "text": f"knob {first} is {first}0",
                "part": 0,
                "quote": f"knob {first} is {first}0 units",
            },
            {
                "text": f"knob {first + 1} is {first + 1}0",
                "part": 1,
                "quote": f"knob {first + 1} is {first + 1}0 units",
                "kind": RESULT,
            },
        ]
    }


def test_a_big_reference_is_asked_in_groups_and_each_group_restarts_at_part_0(
    monkeypatch,
):
    client = FakeClient(answers=answer_for_group)

    found = make(monkeypatch, client, chunks=EIGHTEEN)("A-1")

    assert len(client.calls) == 2
    for prompt, _, _ in client.calls:
        assert "[part 0]" in prompt and "[part 10]" not in prompt
    # The second group's part 0 is part 10 of the reference.
    assert {c.source for c in found} == {
        "[paper.md · part 0]",
        "[paper.md · part 1]",
        "[paper.md · part 10]",
        "[paper.md · part 11]",
    }


def test_the_groups_are_asked_at_the_same_time(monkeypatch):
    barrier = threading.Barrier(2, timeout=5)

    def answers(prompt):
        barrier.wait()
        return answer_for_group(prompt)

    found = make(monkeypatch, FakeClient(answers=answers), chunks=EIGHTEEN)("A-1")

    assert len(found) == 4


def test_the_kind_of_each_claim_is_kept(monkeypatch):
    found = make(monkeypatch, FakeClient(answers=answer_for_group), chunks=EIGHTEEN)(
        "A-1"
    )

    assert [c.kind for c in found].count(RESULT) == 2


def test_a_group_that_fails_leaves_no_claims_at_all(monkeypatch):
    # D165: a half list would be saved and read as the whole paper, so the
    # step fails and the next try makes every group again.
    def answers(prompt):
        if "knob 0 " in prompt:
            return AllFreeTiersExhausted(())
        return answer_for_group(prompt)

    extract = make(monkeypatch, FakeClient(answers=answers), chunks=EIGHTEEN)

    with pytest.raises(ClaimsError, match="1 of 2 groups"):
        extract("A-1")


def test_a_dropped_connection_gives_no_claims_and_the_answer_goes_on(monkeypatch):
    # The claims are a safety net: a read that fails is a ClaimsError, which the
    # claims node turns into "no claims", never a raw database error.
    extract = make(
        monkeypatch, FakeClient(GOOD), error=psycopg.OperationalError("gone")
    )

    with pytest.raises(ClaimsError, match="could not read"):
        extract("A-1")


def test_a_reference_that_is_code_gives_no_claims_and_asks_no_model(monkeypatch):
    # D146: a code reference states no claims; the comparison reads its code.
    code = StoredChunk(
        chunk_index=0,
        text="LR = 0.1",
        header="[train.py · part 0]",
        source="train.py",
        start_line=1,
        end_line=1,
    )
    client = FakeClient(GOOD)

    assert make(monkeypatch, client, chunks=[code])("A-1") == ()
    assert client.calls == []


def code_chunk(index, text, source="train.py"):
    return StoredChunk(
        chunk_index=index,
        text=text,
        header=f"[{source} · part {index}]",
        source=source,
        start_line=1,
        end_line=1,
    )


def test_a_repository_with_a_readme_is_still_code_and_asks_no_model(monkeypatch):
    # D166: before, one README made the whole repository a "paper".
    client = FakeClient(GOOD)
    chunks = [code_chunk(0, "LR = 0.1; " * 300), code_chunk(1, "# Readme", "README.md")]

    assert make(monkeypatch, client, chunks=chunks)("A-1") == ()
    assert client.calls == []


def test_the_script_beside_a_paper_gives_no_claims_and_is_never_sent(monkeypatch):
    # D166: only the text files of a paper side are read for claims.
    client = FakeClient(GOOD)
    chunks = [*TWO_PARTS, code_chunk(2, "SCRIPT_LINE = 1", "plot.py")]

    found = make(monkeypatch, client, chunks=chunks)("A-1")

    assert len(found) == 2
    assert all("SCRIPT_LINE" not in prompt for prompt, _, _ in client.calls)


# Two groups of 60 claims each: 120 claims, more than CLAIMS_KEEP. Every third
# claim is a reported result.
def many_claims(prompt):
    if "THE CLAIMS (" in prompt:
        raise AssertionError("the rank prompt went to the claims client")
    first = int(prompt.split("knob ", 1)[1].split(" ", 1)[0])
    return {
        "claims": [
            {
                "text": f"fact {first}-{i}",
                "part": 0,
                "quote": "units",
                "kind": RESULT if i % 3 == 0 else "method",
            }
            for i in range(60)
        ]
    }


def make_ranked(monkeypatch, rank, *, summary="THE PAPER IN SHORT"):
    def fake_read(conn, artifact_id):
        return tuple(EIGHTEEN)

    monkeypatch.setattr(file_parts, "read_chunks", fake_read)
    return claims.make_claims_extractor(
        object(),
        FakeClient(answers=many_claims),
        rank=rank,
        summary=lambda artifact_id: summary,
    )


def test_a_long_list_is_ranked_with_the_summary_and_cut_to_the_top(monkeypatch):
    # D167: the order puts the last 100 first, so they are the ones kept, and
    # they stay in their own order.
    rank = FakeClient({"order": list(reversed(range(120)))})
    # join_claims takes the two groups in turn: 0-0, 10-0, 0-1, 10-1, ...
    joined = [f"fact {group}-{i}" for i in range(60) for group in (0, 10)]

    kept = make_ranked(monkeypatch, rank)("A-1")

    assert [c.text for c in kept] == joined[120 - CLAIMS_KEEP :]
    prompt, max_tokens, tool = rank.calls[0]
    assert "THE PAPER IN SHORT" in prompt
    assert "[119] " in prompt
    assert max_tokens == CLAIMS_RANK_MAX_TOKENS
    assert tool.name == "order_claims"


def test_with_no_summary_the_rank_still_runs_without_one(monkeypatch):
    rank = FakeClient({"order": list(range(120))})

    kept = make_ranked(monkeypatch, rank, summary="")("A-1")

    assert len(kept) == CLAIMS_KEEP
    assert "THE SUMMARY OF THE REFERENCE" not in rank.calls[0][0]


def test_when_no_tier_ranks_the_method_claims_are_kept_first(monkeypatch, caplog):
    # M55: the reported results are what a good order drops first.
    rank = FakeClient(error=AllFreeTiersExhausted(()))

    kept = make_ranked(monkeypatch, rank)("A-1")

    assert len(kept) == CLAIMS_KEEP
    assert sum(c.kind == RESULT for c in kept) == CLAIMS_KEEP - 80
    assert "not ranked" in caplog.text


def test_a_list_that_fits_is_never_ranked(monkeypatch):
    rank = FakeClient({"order": [0]})

    def fake_read(conn, artifact_id):
        return tuple(EIGHTEEN)

    monkeypatch.setattr(file_parts, "read_chunks", fake_read)
    found = claims.make_claims_extractor(
        object(), FakeClient(answers=answer_for_group), rank=rank
    )("A-1")

    assert len(found) == 4
    assert rank.calls == []
