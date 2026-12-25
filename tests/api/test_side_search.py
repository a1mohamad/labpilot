"""Search by meaning and words inside some files (D173)."""

import psycopg
import pytest
import requests

from labpilot.api import side_search
from labpilot.api.errors import ArtifactChanged
from labpilot.embed import EmbeddingError
from labpilot.store import ConnectionFailed, ModelMismatch, SearchHit
from tests.fakes import work

B = work("B", {f"f{n}.py": f"value = {n}" for n in range(6)})


def hit(index, score):
    return SearchHit(
        chunk_index=index, text="", source="", start_line=1, end_line=1, score=score
    )


class Embedder:
    name, model = "fake", "fake-embed"

    def __init__(self, *replies):
        self.replies, self.calls = list(replies), []

    def embed(self, texts, *, task):
        self.calls.append((list(texts), task))
        reply = self.replies.pop(0) if self.replies else None
        if isinstance(reply, Exception):
            raise reply
        return type("Batch", (), {"vectors": [(float(n),) for n in range(len(texts))]})


@pytest.fixture
def world(monkeypatch):
    """The store and the embedder, faked. `dense` and `words` hold what each query of
    a search finds."""

    class World:
        embedder = Embedder()
        dense = {0.0: [hit(100, 0.9), hit(101, 0.5)], 1.0: [hit(102, 0.9)]}
        words = {"one": [hit(100, 9.0)], "two": [hit(103, 4.0)]}
        asked = []

    world = World()
    artifact = type("Artifact", (), {"embedding_model": "fake-embed"})
    stored = type("Stored", (), {"artifact": artifact})

    def search(conn, id_, vector, *, model, limit, sources):
        world.asked.append(("dense", sources))
        found = world.dense[vector[0]]
        if isinstance(found, Exception):
            raise found
        return found

    def words(conn, id_, query, *, limit, sources):
        world.asked.append(("words", sources))
        found = world.words.get(query, [])
        if isinstance(found, Exception):
            raise found
        return found

    monkeypatch.setattr(side_search, "measure", lambda conn, id_: stored)
    monkeypatch.setattr(side_search, "search", search)
    monkeypatch.setattr(side_search, "bm25_search", words)
    monkeypatch.setattr(side_search, "MIGRATION", [world.embedder])
    monkeypatch.setattr(side_search.time, "sleep", lambda seconds: None)
    world.asked = []
    return world


def found(queries, **given):
    chunks = side_search.search_side(None, B, queries, **{"limit": 9, **given})
    return [chunk.chunk_index for chunk in chunks]


def test_all_queries_are_embedded_in_one_call_as_queries(world):
    found(["one", "two"])
    assert world.embedder.calls == [(["one", "two"], "query")]


def test_what_meaning_and_words_find_together_comes_first(world):
    assert found(["one", "two"])[0] == 100
    assert set(found(["one", "two"])) == {100, 101, 102, 103}


def test_only_the_named_files_are_searched_by_both_ways(world):
    found(["one"], sources={"f1.py"})
    assert world.asked == [("dense", {"f1.py"}), ("words", {"f1.py"})]


def test_the_limit_cuts_the_joined_list(world):
    assert len(found(["one", "two"], limit=2)) == 2


def test_without_the_embedder_the_words_still_find_the_code(world):
    # A dead embedder must never lose the whole answer (2026-12-25).
    broken = EmbeddingError("no")
    broken.__cause__ = requests.exceptions.SSLError("eof")
    world.embedder.replies = [broken, broken]
    assert found(["one", "two"]) == [100, 103]
    assert len(world.embedder.calls) == 2


def test_an_embedder_that_only_was_busy_is_asked_once_more(world):
    world.embedder.replies = [EmbeddingError("busy", status=429)]
    assert 102 in found(["one", "two"]) and len(world.embedder.calls) == 2


def test_a_refusal_that_waiting_cannot_fix_is_not_repeated(world):
    world.embedder.replies = [EmbeddingError("bad", status=400)]
    assert found(["one"]) == [100] and len(world.embedder.calls) == 1


def test_a_model_that_is_gone_leaves_the_words(world, monkeypatch):
    monkeypatch.setattr(side_search, "MIGRATION", [])
    assert found(["two"]) == [103]


@pytest.mark.parametrize(
    "error", [ConnectionFailed("gone"), psycopg.OperationalError("gone")]
)
def test_words_that_fail_leave_the_meaning(world, error):
    world.words = {"one": error}
    assert found(["one"]) == [100, 101]


def test_a_first_search_without_the_database_finds_nothing_and_goes_on(world):
    world.dense = {0.0: psycopg.OperationalError("gone")}
    assert side_search.search_or_nothing(None, B, ["one"], limit=9) == ()
    with pytest.raises(psycopg.OperationalError):
        found(["one"])


def test_a_work_stored_again_in_the_middle_is_a_conflict(world):
    world.dense = {0.0: ModelMismatch("other model")}
    with pytest.raises(ArtifactChanged):
        found(["one"])


def test_blank_queries_ask_nobody(world):
    assert found([" ", ""]) == [] and world.embedder.calls == []


class Ranked:
    def __init__(self, order):
        self.order = order


def test_a_reranker_orders_what_is_left_by_the_first_query(world):
    asked = []

    def rank(query, texts):
        asked.append((query, len(texts)))
        return Ranked(tuple(reversed(range(len(texts)))))

    plain = found(["one", "two"])
    assert found(["one", "two"], limit=2, rank=rank) == plain[::-1][:2]
    assert asked == [("one", 4)]


def test_a_reranker_is_not_asked_when_everything_is_kept(world):
    def rank(query, texts):
        raise AssertionError("nothing to choose")

    assert len(found(["one", "two"], rank=rank)) == 4
