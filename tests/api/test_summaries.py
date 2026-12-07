from types import SimpleNamespace

import psycopg
import pytest

from labpilot.api import file_parts, summaries
from labpilot.api.errors import (
    GenerationUnavailable,
    StorageUnavailable,
    UnknownArtifactId,
)
from labpilot.llm import AllFreeTiersExhausted
from labpilot.prompts import SUMMARY_MAX_TOKENS
from labpilot.store import StoredChunk, UnknownArtifact


def chunk(index: int, text: str) -> StoredChunk:
    return StoredChunk(
        chunk_index=index,
        text=text,
        header=f"[a.py · part {index}]",
        source="a.py",
        start_line=1,
        end_line=2,
    )


class FakeClient:
    def __init__(self, error: Exception | None = None):
        self.error = error
        self.calls = []

    def generate(self, prompt, *, max_tokens):
        self.calls.append((prompt, max_tokens))
        if self.error:
            raise self.error
        return SimpleNamespace(text="a short summary")


def make(monkeypatch, client, *, chunks=(), error=None):
    def fake_read(conn, artifact_id):
        if error:
            raise error
        return tuple(chunks)

    monkeypatch.setattr(file_parts, "read_chunks", fake_read)
    return summaries.make_summarizer(object(), client)


def test_the_summary_is_the_text_the_model_wrote(monkeypatch):
    summarize = make(monkeypatch, FakeClient(), chunks=[chunk(0, "alpha body")])

    assert summarize("A-1") == "a short summary"


def test_the_model_is_given_the_parts_and_a_token_budget(monkeypatch):
    client = FakeClient()
    chunks = [chunk(0, "alpha body"), chunk(1, "beta body")]

    make(monkeypatch, client, chunks=chunks)("A-1")

    prompt, max_tokens = client.calls[0]
    assert "alpha body" in prompt
    assert "beta body" in prompt
    assert max_tokens == SUMMARY_MAX_TOKENS


def test_an_unknown_artifact_becomes_the_api_error(monkeypatch):
    summarize = make(monkeypatch, FakeClient(), error=UnknownArtifact("no artifact"))

    with pytest.raises(UnknownArtifactId):
        summarize("A-missing")


def test_when_every_tier_fails_the_error_becomes_the_api_error(monkeypatch):
    client = FakeClient(error=AllFreeTiersExhausted(()))
    summarize = make(monkeypatch, client, chunks=[chunk(0, "alpha body")])

    with pytest.raises(GenerationUnavailable):
        summarize("A-1")


def test_a_dropped_connection_is_the_storage_error(monkeypatch):
    summarize = make(monkeypatch, FakeClient(), error=psycopg.OperationalError("gone"))

    with pytest.raises(StorageUnavailable, match="could not read"):
        summarize("A-1")


class GroupClient(FakeClient):
    def __init__(self, fail_parts=0):
        super().__init__()
        self.fail_parts = fail_parts

    def generate(self, prompt, *, max_tokens):
        self.calls.append((prompt, max_tokens))
        if "This is group" in prompt and self.fail_parts:
            self.fail_parts -= 1
            raise AllFreeTiersExhausted(())
        return SimpleNamespace(text=f"section {len(self.calls)}")


def big_chunks():
    # Three files of ~7,000 tokens each: three groups of at most 12,000.
    return [
        StoredChunk(
            chunk_index=i,
            text="x" * 21_000,
            header=f"[f{i}.py]",
            source=f"f{i}.py",
            start_line=1,
            end_line=1,
        )
        for i in range(3)
    ]


def test_a_big_side_is_summarized_in_parts_then_joined(monkeypatch):
    client = GroupClient()
    monkeypatch.setattr(summaries, "SavedResults", lambda conn: SavedStub())

    text = make(monkeypatch, client, chunks=big_chunks())("A-1")

    parts = [c for c in client.calls if "This is group" in c[0]]
    final = [c for c in client.calls if "REFERENCE SUMMARY" in c[0]]
    assert len(parts) == 3 and len(final) == 1
    assert final[0][1] == SUMMARY_MAX_TOKENS
    assert text == "section 4"


def test_a_failed_part_is_left_out_and_the_final_summary_is_told(monkeypatch):
    client = GroupClient(fail_parts=1)
    monkeypatch.setattr(summaries, "SavedResults", lambda conn: SavedStub())

    make(monkeypatch, client, chunks=big_chunks())("A-1")

    final = client.calls[-1][0]
    assert "Below are 2 section summaries" in final
    assert "1 groups FAILED" in final


def test_when_every_part_fails_the_summary_fails(monkeypatch):
    client = GroupClient(fail_parts=3)
    monkeypatch.setattr(summaries, "SavedResults", lambda conn: SavedStub())

    with pytest.raises(GenerationUnavailable):
        make(monkeypatch, client, chunks=big_chunks())("A-1")


class SavedStub:
    def __init__(self):
        self.kept = []

    def get_or_make(self, step, key, artifacts, make, *, quiet=False):
        self.kept.append((step, key))
        return make()
