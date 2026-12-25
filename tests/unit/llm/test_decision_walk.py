"""The walk over the decision models and their keys (D182)."""

import pytest

from labpilot.llm import AllFreeTiersExhausted, LLMError
from labpilot.llm.decisions import DecisionModel, walk, yes_no
from labpilot.llm.decisions.client import Answer
from labpilot.llm.registry import GOOGLE_KEYS

ONE = DecisionModel("GOOGLE", "decision-1")
TWO = DecisionModel("GOOGLE", "decision-2")
CLEF = DecisionModel("CLOUDFLARE", "clef")
ASK = {"ok": yes_no("Is it so?")}
YES = {"ok": Answer("noul", 0.9)}


@pytest.fixture
def replies(monkeypatch):
    """What each call gives, in order; `asked` holds (model, key) of every call."""
    given, asked = [], []

    def decide(model, text, questions, *, timeout):
        asked.append((model.model, model.key))
        reply = given.pop(0) if given else YES
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(walk, "decide", decide)
    monkeypatch.setattr(walk, "_turn", iter(range(100)))
    return given, asked


def test_the_first_model_answers_and_says_who_it_was(replies):
    got = walk.decide_with([ONE, CLEF], "text", ASK)
    assert (got.model.model, got.answers) == ("decision-1", YES)
    assert len(replies[1]) == 1


def test_a_busy_key_is_followed_by_the_next_key_and_then_the_next_model(replies):
    given, asked = replies
    given += [LLMError("busy", status=503), LLMError("full", status=429)]
    got = walk.decide_with([ONE, CLEF], "text", ASK)
    assert got.model.model == "clef"
    assert asked == [("decision-1", k) for k in GOOGLE_KEYS[:2]] + [("clef", "")]


@pytest.mark.parametrize("status", [400, 404])
def test_a_refused_request_is_not_sent_to_another_key(replies, status):
    given, asked = replies
    given += [LLMError("refused", status=status)]
    walk.decide_with([ONE, TWO], "text", ASK)
    assert [model for model, _ in asked] == ["decision-1", "decision-2"]


def test_every_call_starts_at_the_next_key(replies):
    for _ in range(3):
        walk.decide_with([ONE], "text", ASK)
    assert [key for _, key in replies[1]] == list(GOOGLE_KEYS[:3])


def test_a_key_whose_minute_is_full_is_not_asked(replies, monkeypatch):
    full = {f"{key}:decision-1" for key in GOOGLE_KEYS[:-1]}
    monkeypatch.setattr(walk, "book", lambda pool, **_: 30.0 if pool in full else 0.0)
    walk.decide_with([ONE], "text", ASK)
    assert replies[1] == [("decision-1", GOOGLE_KEYS[-1])]


def test_a_text_is_booked_with_the_free_limits_of_google(replies, monkeypatch):
    booked = {}
    monkeypatch.setattr(walk, "book", lambda pool, **limits: booked.update(limits) or 0)
    walk.decide_with([ONE], "x" * 3_000, ASK)
    assert booked["tokens"] > 1_000
    assert (booked["token_limit"], booked["request_limit"]) == (50_000, 200)


def test_when_nobody_answers_the_caller_hears_every_reason(replies):
    replies[0].extend([LLMError("busy", status=503)] * 3)
    with pytest.raises(AllFreeTiersExhausted) as caught:
        walk.decide_with([ONE, CLEF], "text", ASK)
    assert len(caught.value.attempts) == 3


def test_the_walk_ends_when_its_time_is_over(replies):
    with pytest.raises(AllFreeTiersExhausted):
        walk.decide_with([ONE, CLEF], "text", ASK, total_seconds=0.0)
    assert replies[1] == []
