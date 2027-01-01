"""Whole questions over a REAL database: rows, search, saved checks and chats.

tests/api/test_ask.py runs the same questions with the database faked. Here only the
models and the embedder are fakes, so these tests hold the joins: the rows that come
back, the two searches of Postgres, and what a chat saves and reads again.
`database` marked and free: no API quota.
"""

from __future__ import annotations

from dataclasses import make_dataclass

import pytest
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import START, StateGraph
from langgraph.types import interrupt
from typing_extensions import TypedDict

from labpilot.agent import Chain, Finding, Need, Notes, Place, first_round
from labpilot.api import asking, deciding, side_search
from labpilot.api.checkpoints import open_saver
from labpilot.api.contracts import Comparison, Question
from labpilot.api.errors import ArtifactChanged, NothingToAnswer, UnknownArtifactId
from labpilot.embed import EmbeddingBatch, EmbeddingError
from labpilot.ingest import chunk_bytes
from labpilot.llm import Answer, Decided, LLMResult
from labpilot.store import (
    ArtifactRecord,
    ChunkRecord,
    ModelMismatch,
    make_pool,
    write_artifact,
)
from tests.fakes import (
    CLEAR,
    NEED,
    TRAIN_A,
    TRAIN_B,
    investigator,
)

pytestmark = pytest.mark.database

DIM = 3
V = (1.0, 0.0, 0.0)


class Embedder:
    """One fake space. `calls` holds the texts of every call."""

    name, model, dim = "Fake", "fake-embed", DIM

    def __init__(self, broken: bool = False) -> None:
        self.calls: list[list[str]] = []
        self.broken = broken

    def embed(self, texts, *, task="document"):
        self.calls.append(list(texts))
        if self.broken:
            raise EmbeddingError("the network is down")
        vectors = tuple(V for _ in texts)
        return EmbeddingBatch(vectors, model=self.model, dim=DIM, prompt_tokens=0)


@pytest.fixture
def embedder(monkeypatch) -> Embedder:
    fake = Embedder()
    monkeypatch.setattr(side_search, "MIGRATION", (fake,))
    monkeypatch.setattr(side_search, "EMBED_WAITS", ())
    monkeypatch.setattr(asking, "rank", None)  # the order of the search, no network
    return fake


def store(
    db, side: str, files: dict[str, str], *, whole: bool = True, name: str = ""
) -> str:
    """Store a work as an upload does. `whole=False` is a work of an older version: its
    chunks only."""
    artifact_id = name or f"{side}-ask"
    chunks = [
        chunk
        for source, text in files.items()
        for chunk in chunk_bytes(
            text.encode(), source=source, side=side, artifact_id=artifact_id
        )
    ]
    write_artifact(
        db,
        ArtifactRecord(
            id=artifact_id,
            name=f"{side} work",
            side=side,
            embedding_model=Embedder.model,
            dim=DIM,
        ),
        [
            ChunkRecord(
                chunk_index=number,
                text=chunk.text,
                header=chunk.header,
                source=chunk.source,
                start_line=chunk.start_line,
                end_line=chunk.end_line,
                vector=V,
            )
            for number, chunk in enumerate(chunks)
        ],
        files if whole else None,
    )
    return artifact_id


@pytest.fixture
def pair(db) -> tuple[str, str]:
    return store(db, "A", {"a.py": TRAIN_A}), store(db, "B", {"b.py": TRAIN_B})


def ask(db, pair, client, question="why worse?", **given):
    return asking.ask(db, *pair, question=question, client=client, **given)


# ---- the rows


def test_the_answer_reads_the_stored_files_letter_by_letter(db, pair):
    client = investigator()
    out = ask(db, pair, client)
    assert isinstance(out, Comparison)
    assert {chunk.text for chunk in out.chunks} == {TRAIN_A, TRAIN_B}
    assert "B: `RATE = 0.5` (b.py" in client.prompts_of("")[-1]


def test_a_work_of_an_older_version_is_read_from_its_chunks(db):
    pair = (
        store(db, "A", {"a.py": TRAIN_A}, whole=False),
        store(db, "B", {"b.py": TRAIN_B}, whole=False),
    )
    out = ask(db, pair, investigator())
    assert any("return x * RATE" in chunk.text for chunk in out.chunks)
    # What was read in a rebuilt text is not saved: a new upload repairs the text.
    assert ask(db, pair, investigator()).reused == ()


def test_an_unknown_work_is_refused(db, pair):
    with pytest.raises(UnknownArtifactId):
        ask(db, (pair[0], "B-gone"), investigator())


# ---- the search inside a big work


@pytest.fixture
def big_pair(db, embedder, monkeypatch) -> tuple[str, str]:
    """Two works that do not fit whole, because the limit is small here: a real big
    pair would cost hundreds of rows over the network."""
    monkeypatch.setattr(first_round, "WHOLE_TOKENS", 1_000)
    monkeypatch.setattr(first_round, "READ_WHOLE_TOKENS", 1_000)
    monkeypatch.setattr("labpilot.agent.choose.SMALL_FILE_TOKENS", 500)
    monkeypatch.setattr("labpilot.api.best_places.BEST_TOKENS", 1_000)

    def files(rate: float, word: str) -> dict[str, str]:
        body = "".join(f"    {word}_{n} = {word}({n}) * offset\n" for n in range(30))
        parts = [f"def {word}_part_{n}(offset):\n{body}" for n in range(12)]
        clip = f"def clip(grads):\n    CLIP_NORM = {rate}\n    return {word}(grads)\n"
        log = f"def log_{word}():\n    pass\n"
        return {"net.py": "\n\n".join([*parts, clip]), "log.py": log}

    return store(db, "A", files(0.5, "step")), store(db, "B", files(5.0, "move"))


PLACES = {
    "guesses": ["the clip norm"],
    "a_places": ["net.py"],
    "b_places": ["net.py"],
    "searches": [{"side": "B", "words": "CLIP_NORM"}],
}
CLIP = {"a_line": "CLIP_NORM = 0.5", "b_line": "CLIP_NORM = 5.0", "what": "the clip"}
CLIP |= {"how": "it clips less", "effect": "changes", "a_piece": 1, "b_piece": 1}


def test_the_best_functions_of_a_big_pair_are_read_without_any_search(
    db, embedder, big_pair, monkeypatch
):
    def the_clip_is_best(models, text, questions, *, total_seconds):
        pieces = text.split("=== PIECE ")[1:]
        chances = {p.split(" ===")[0]: 0.1 + 0.8 * ("CLIP_NORM" in p) for p in pieces}
        answers = {n: Answer("noul", chance) for n, chance in chances.items()}
        return Decided(models[0], answers)

    monkeypatch.setattr("labpilot.api.best_places.decide_with", the_clip_is_best)
    monkeypatch.setattr("labpilot.agent.choose.SIDE_TOKENS", 500)
    client = investigator(list_differences={"differences": [CLIP]})
    ask(db, big_pair, client)
    compared = client.prompts_of("list_differences")[0]
    assert "CLIP_NORM = 0.5" in compared and "CLIP_NORM = 5.0" in compared
    assert client.prompts_of("choose_places") == [] and embedder.calls == []


def test_a_big_pair_is_searched_inside_the_chosen_files(db, embedder, big_pair):
    # Every vector is equal here, so only the words can find the clip.
    client = investigator(
        choose_places=PLACES,
        list_differences={"differences": [CLIP]},
        write_question={**CLEAR, "clear_question": "Why does CLIP_NORM differ?"},
    )
    out = ask(db, big_pair, client)
    # One call for all queries of a side: several at one moment broke on a VPN.
    assert sorted(map(len, embedder.calls)) == [1, 2]
    compared = client.prompts_of("list_differences")[0]
    assert "CLIP_NORM = 0.5" in compared and "CLIP_NORM = 5.0" in compared
    assert "def log" not in compared
    # Never the whole file, and the reply says how much was read.
    assert compared.count("def step_part_") < 12
    assert 0 < sum(c.side == "B" for c in out.chunks) < out.totals["B"]


def test_a_dead_embedder_leaves_the_search_by_words(db, embedder, big_pair):
    embedder.broken = True
    client = investigator(
        choose_places=PLACES,
        write_question={**CLEAR, "clear_question": "Why does CLIP_NORM differ?"},
    )
    ask(db, big_pair, client)
    assert "CLIP_NORM = 5.0" in client.prompts_of("list_differences")[0]


def test_a_work_that_is_stored_again_during_the_question_is_a_conflict(
    db, big_pair, monkeypatch
):
    def stored_again(*args, **kwargs):
        raise ModelMismatch("another embedder now")

    monkeypatch.setattr(side_search, "search", stored_again)
    with pytest.raises(ArtifactChanged, match="ask again"):
        ask(db, big_pair, investigator(choose_places=PLACES))


# ---- what a check found, saved for every chat


def test_the_same_question_in_another_chat_reads_the_saved_check(db, chat_tables, pair):
    ask(db, pair, investigator(), thread_id="one")
    client = investigator()
    again = ask(db, pair, client, thread_id="two")
    assert client.prompts_of("list_differences") == []
    assert again.reused == ("compare",)


def test_another_question_starts_with_what_was_found_before(db, pair):
    ask(db, pair, investigator())
    other = {**CLEAR, "clear_question": "Which settings differ?"}
    client = investigator(write_question=other)
    ask(db, pair, client, "which settings?")
    assert "findings of earlier questions" in client.prompts_of("")[-1]


def test_a_saved_check_goes_when_one_of_its_works_is_stored_again(db, pair):
    ask(db, pair, investigator())
    store(db, "B", {"b.py": TRAIN_B})
    client = investigator()
    ask(db, pair, client)
    assert len(client.prompts_of("list_differences")) == 2


# ---- the chat


def rows(db, table: str, thread_id: str) -> int:
    query = f"select count(*) from {table} where thread_id = %s"
    return db.execute(query, (thread_id,)).fetchone()[0]


def values(db, thread_id: str) -> dict:
    saved = open_saver(db).get_tuple({"configurable": {"thread_id": thread_id}})
    return saved.checkpoint["channel_values"]


def test_a_chat_comes_back_as_real_objects_and_holds_no_code(
    db, chat_tables, pair, caplog
):
    for question in ("why worse?", "and the second?"):
        client = investigator()
        ask(db, pair, client, question, thread_id="memory")
    held = values(db, "memory")
    assert held["history"] == ["Why is B worse?", "Why is B worse?"]
    assert isinstance(held["result"], LLMResult) and isinstance(held["need"], Need)
    notes = held["notes"]
    assert isinstance(notes, Notes) and isinstance(notes.findings[0], Finding)
    assert isinstance(notes.chains[0], Chain)
    assert isinstance(notes.findings[0].a.place, Place)
    # The code is read again for every question: a chat keeps the places and the single
    # lines that a finding or a checked step quotes (D174).
    assert "return x * RATE" in repr(held) and "def train(x):" not in repr(held)
    assert "Blocked" not in caplog.text


def test_a_follow_up_gets_the_whole_last_answer(db, chat_tables, pair):
    # D104: "fix bug 1" needs the part that names bug 1, and that is at the START.
    long = "START: bug 1 is the clip norm. " + "x" * 9_000 + " END."
    ask(db, pair, investigator(text=long), thread_id="long")
    client = investigator()
    ask(db, pair, client, "fix bug 1", thread_id="long")
    assert "START: bug 1 is the clip norm." in client.prompts_of("write_question")[0]


def test_a_corrected_file_in_the_same_chat_is_checked_and_not_remembered(
    db, chat_tables, pair, monkeypatch
):
    ask(db, pair, investigator(), thread_id="fixed")
    monkeypatch.setattr(deciding, "_saved_is_enough", lambda state: True)
    same = investigator()
    ask(db, pair, same, "say it shorter", thread_id="fixed")
    assert same.prompts_of("list_differences") == []
    fixed = store(db, "B", {"b.py": TRAIN_A}, name="B-fixed")
    client = investigator(list_differences={"differences": []})
    ask(db, (pair[0], fixed), client, "is it fixed now?", thread_id="fixed")
    # The new file is a copy of A, so code itself answers from the copy check.
    assert "identical" in client.prompts_of("")[-1]


def test_only_the_newest_copy_of_a_chat_stays(db, chat_tables, pair):
    ask(db, pair, investigator(), thread_id="alone")
    ask(db, pair, investigator(), thread_id="busy")
    blobs = rows(db, "checkpoint_blobs", "busy")
    for _ in range(2):
        ask(db, pair, investigator(), thread_id="busy")
    assert rows(db, "checkpoints", "busy") == 1
    assert rows(db, "checkpoint_writes", "busy") == 0
    assert rows(db, "checkpoint_blobs", "busy") <= blobs + 1
    assert rows(db, "checkpoints", "alone") == 1


def test_a_question_with_no_chat_saves_nothing(db, chat_tables, pair):
    before = db.execute("select count(*) from checkpoints").fetchone()
    ask(db, pair, investigator())
    assert db.execute("select count(*) from checkpoints").fetchone() == before


def test_a_chat_is_saved_and_cleaned_through_a_real_pool(
    db, chat_tables, schema_url, pair
):
    """The connection of the request can be closed by the server during a long answer,
    so the save and the clean-up take a checked one from the pool (2026-10-25)."""
    pool = make_pool(schema_url)
    try:
        for _ in range(2):
            ask(db, pair, investigator(), thread_id="pool", pool=pool)
        assert not pool.closed
    finally:
        pool.close()
    assert len(values(db, "pool")["history"]) == 2
    assert rows(db, "checkpoints", "pool") == 1


# ---- the pause (D109)

ASKS = {**CLEAR, "ask": "Which score did you get?"}


def test_the_pause_is_saved_and_the_reply_goes_on_from_it(db, chat_tables, pair):
    client = investigator(write_question=ASKS)
    paused = ask(db, pair, client, thread_id="pause")
    assert paused == Question(text="Which score did you get?")
    assert client.prompts_of("list_differences") == []
    out = ask(db, pair, client, thread_id="pause", reply="0.72")
    assert isinstance(out, Comparison)
    assert "said: 0.72" in client.prompts_of("list_differences")[0]
    assert len(client.prompts_of("write_question")) == 1
    with pytest.raises(NothingToAnswer):
        ask(db, pair, client, thread_id="pause", reply="0.72")


# ---- a chat of the version before the redesign

OldPlan = make_dataclass("Plan", [("steps", tuple)], namespace={})
OldPlan.__module__ = "labpilot.agent.plan"  # a class that does not exist any more


class OldState(TypedDict, total=False):
    question: str
    history: list
    last_answer: str
    plan: object
    fits: bool
    chunks: list


def old_chat(db, thread_id: str, *, paused: bool = False) -> None:
    """A chat as the old graph saved it: other steps, other values, a gone class."""

    def plan(state):
        if paused:
            interrupt({"question": "Which F1 did you get?"})
        answer = {"history": ["What is the clip norm?"], "last_answer": "It is 0.5."}
        return {**answer, "plan": OldPlan(("find_bugs",)), "chunks": [], "fits": True}

    graph = StateGraph(OldState)
    graph.add_node("plan_old", plan)
    graph.add_edge(START, "plan_old")
    saver = PostgresSaver(db)
    saver.supports_pipeline = False
    config = {"configurable": {"thread_id": thread_id}}
    graph.compile(checkpointer=saver).invoke({"question": "?"}, config)


def test_an_old_chat_goes_on_with_its_question_and_its_last_answer(
    db, chat_tables, pair
):
    old_chat(db, "old")
    client = investigator()
    out = ask(db, pair, client, "and in B?", thread_id="old")
    assert isinstance(out, Comparison)
    rewrite = client.prompts_of("write_question")[0]
    assert "What is the clip norm?" in rewrite and "It is 0.5." in rewrite
    assert values(db, "old")["history"] == ["What is the clip norm?", "Why is B worse?"]


def test_a_reply_to_a_pause_of_the_old_version_ends_cleanly(db, chat_tables, pair):
    # Its step is gone, so there is nothing to go on from: the person asks again.
    old_chat(db, "old-pause", paused=True)
    with pytest.raises(NothingToAnswer):
        ask(db, pair, investigator(), thread_id="old-pause", reply="0.8")
    assert isinstance(ask(db, pair, investigator(), thread_id="old-pause"), Comparison)


def test_a_chat_without_files_reads_no_row(db, chat_tables):
    client = investigator(decide_need={**NEED, "files": False}, text="Adam is ...")
    out = ask(db, ("", ""), client, "what is Adam?", thread_id="chat")
    assert out.result.text == "Adam is ..." and out.chunks == ()
