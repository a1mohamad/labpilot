"""What is allowed into the saved chat, without a database.

LangGraph writes the state to Postgres as bytes and reads it back later. A class
it has not been told about does not raise when it is read: it quietly comes
back as a plain dict and leaves one log line. So these tests look at the TYPE
that comes back, which is the only thing that shows the difference.
"""

import logging

import pytest

from labpilot.agent import (
    BUG,
    CHANGES,
    PROVEN,
    Action,
    Claim,
    Correspondence,
    Finding,
    Guess,
    Look,
    Need,
    Notes,
    Place,
    Proof,
)
from labpilot.api.checkpoints import SERDE, _OneAtATime, open_saver
from labpilot.ingest import Chunk
from labpilot.llm import Attempt, LLMResult
from labpilot.store import ArtifactRecord, StoredArtifact

RECORD = ArtifactRecord(
    id="A-x", name="paper.md", side="A", embedding_model="codestral-embed", dim=3
)
CHUNK = Chunk(
    text="lr = 3e-4",
    source="train.py",
    start_line=1,
    end_line=1,
    side="B",
    artifact_id="B-x",
    chunk_index=0,
)
RESULT = LLMResult(
    text="an answer",
    model="fake",
    tier=1,
    finish_reason="STOP",
    attempts=(Attempt(tier=1, model="other", error="HTTP 429"),),
)
STORED = StoredArtifact(artifact=RECORD, chunks=1, files=1, characters=9)
CORRESPONDENCE = Correspondence("NONE", "they are about different things")
CLAIM = Claim(
    "the time step is 0.01 s",
    "[paper.md · 4 Setup · lines 10-19]",
    "time step is 0.01 s",
)
PLACE = Place("B", "train.py", 1, 9, "fit")
FINDING = Finding(
    BUG, "the step is lost", CHANGES, "it never learns", b=Proof(PLACE, "t = 0")
)
GUESS = Guess("the step", "supported", "it is lost", (0,))
ACTION = Action("read", b=("train.py::fit",), places=(PLACE,))
NOTES = Notes((GUESS,), (FINDING,), ("read fit",), ("read||fit|",), (PLACE,), True)
NEED = Need(True, ("A", "B"), "differ")
LOOK = Look("compared", (PLACE,), (FINDING,))


def round_trip(value):
    return SERDE.loads_typed(SERDE.dumps_typed(value))


@pytest.mark.parametrize(
    "value",
    [
        CLAIM,
        CHUNK,
        RESULT,
        STORED,
        RECORD,
        CORRESPONDENCE,
        NEED,
        NOTES,
        GUESS,
        FINDING,
        PLACE,
        ACTION,
        LOOK,
    ],
    ids=lambda value: type(value).__name__,
)
def test_every_class_in_the_state_comes_back_as_itself(value, caplog):
    with caplog.at_level(logging.WARNING):
        back = round_trip(value)

    assert type(back) is type(value)
    assert caplog.text == ""


def test_a_class_nested_inside_another_comes_back_as_itself_too():
    back = round_trip(RESULT)

    assert isinstance(back.attempts[0], Attempt)


def test_the_notes_come_back_with_their_real_values_and_not_as_dicts():
    back = round_trip(NOTES)

    assert back == NOTES
    assert type(back.findings[0].b.place) is Place and PROVEN


def test_an_object_of_a_class_that_is_gone_is_read_without_an_error(monkeypatch):
    """An old chat holds the plan and the findings of the old graph. Their classes are
    gone. Reading such a chat must not crash: those values are of no use any more."""
    import sys
    import types
    from dataclasses import dataclass

    from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

    @dataclass
    class Plan:
        steps: tuple = ()

    Plan.__module__, Plan.__qualname__ = "labpilot.agent.plan", "Plan"
    old = types.ModuleType("labpilot.agent.plan")
    old.Plan = Plan
    monkeypatch.setitem(sys.modules, "labpilot.agent.plan", old)
    state = {"plan": Plan(("find_bugs",)), "history": ["why?"]}
    saved = JsonPlusSerializer(allowed_msgpack_modules=[Plan]).dumps_typed(state)
    monkeypatch.delitem(sys.modules, "labpilot.agent.plan")

    assert SERDE.loads_typed(saved)["history"] == ["why?"]


def test_the_saver_uses_our_list_of_classes():
    assert open_saver(object()).serde is SERDE


def test_the_saver_does_not_use_pipeline_mode():
    assert open_saver(object()).supports_pipeline is False


class Recorder:
    def __init__(self):
        self.calls = []

    def execute(self, query, params=None):
        self.calls.append(("execute", query, params))

    def executemany(self, query, params_seq):
        self.calls.append(("executemany", query, list(params_seq)))

    def fetchone(self):
        return "row"

    def __iter__(self):
        return iter(["a", "b"])


def test_many_rows_are_sent_one_statement_at_a_time_and_never_as_a_batch():
    cursor = Recorder()

    _OneAtATime(cursor).executemany("insert", [(1,), (2,), (3,)])

    assert cursor.calls == [
        ("execute", "insert", (1,)),
        ("execute", "insert", (2,)),
        ("execute", "insert", (3,)),
    ]


def test_everything_else_goes_straight_to_the_real_cursor():
    cursor = _OneAtATime(Recorder())

    assert cursor.fetchone() == "row"
    assert list(cursor) == ["a", "b"]


def test_prune_through_a_pool_takes_a_connection_from_it():
    from psycopg_pool import ConnectionPool

    from labpilot.api.checkpoints import PRUNE, prune

    ran = []

    class Conn:
        def execute(self, query, params):
            ran.append((query, params))

    class Pool(ConnectionPool):
        def connection(self, timeout=None):
            from contextlib import nullcontext

            return nullcontext(Conn())

    prune(Pool("", open=False), "chat-7")

    assert ran == [(PRUNE, {"thread": "chat-7"})]
