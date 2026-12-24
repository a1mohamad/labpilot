"""The client of the decision models: another call, another answer, another list."""

from __future__ import annotations

import pytest
import requests

from labpilot.llm import CHAIN, LLMError, routes
from labpilot.llm.decisions import (
    DECISION_MODELS,
    DecisionModel,
    choice,
    client,
    decide,
    on_key,
    score,
    working,
    yes_no,
)
from labpilot.llm.decisions.models import (
    DEAD,
    NOT_TRUSTED,
    TRUSTED,
    Known,
    as_text,
    read,
)
from scripts.routing.calls import BROKEN, SLOW, kind_of

GOOGLE = DecisionModel("GOOGLE", "gemini-decision-2")
CLEF = DecisionModel("CLOUDFLARE", "@cf/cloudflare/clef-2")
JEV = DecisionModel("NETLIFY", "jev-1.13.0")
QUESTIONS = {
    "ok": yes_no("Is it ok?"),
    "team": choice("Who?", {"a": "first", "b": "second"}),
    "level": score("How bad?", ["not", "a little", "very"]),
}
ANSWERS = {
    "ok": {"type": "noul", "noul": 0.9},
    "team": {"choice": "a", "probabilities": {"a": 0.8, "b": 0.2}, "confidence": 0.7},
    "level": {"score": 1.2, "probabilities": {"0": 0.1, "1": 0.6, "2": 0.3}},
}


class Reply:
    def __init__(self, body, status=200):
        self.status_code, self.body, self.text = status, body, str(body)
        self.headers: dict = {}

    def json(self):
        return self.body


@pytest.fixture
def sent(monkeypatch):
    for name, value in {
        "GOOGLE_API_KEY": "g1",
        "GOOGLE_API_KEY_2": "g2",
        "CLOUDFLARE_API_KEY": "c1",
        "CLOUDFLARE_ACCOUNT_ID": "acc",
        "JEV_PROXY_URL": "https://proxy.invalid/x",
        "JEV_PROXY_SECRET": "j1",
    }.items():
        monkeypatch.setenv(name, value)
    calls = []

    def answer(reply):
        def post(url, headers, json, timeout, allow_redirects):
            calls.append((url, headers, json, allow_redirects))
            if isinstance(reply, Exception):
                raise reply
            return reply

        monkeypatch.setattr(client._SESSION, "post", post)
        return calls

    return answer


def test_every_kind_of_question_has_its_answer(sent):
    sent(Reply({"answers": ANSWERS}))
    got = decide(GOOGLE, "text", QUESTIONS)
    assert (got["ok"].value, got["team"].value, got["level"].value) == (0.9, "a", 1.2)
    assert got["team"].probabilities == {"a": 0.8, "b": 0.2}
    assert got["ok"].confidence is None and got["team"].confidence == 0.7


def test_each_provider_gets_the_text_under_its_own_word(sent):
    calls = sent(Reply({"answers": ANSWERS}))
    for model in (GOOGLE, on_key(GOOGLE, "GOOGLE_API_KEY_2"), CLEF, JEV):
        decide(model, "text", QUESTIONS)
    google, second, clef, jev = calls
    assert google[1] == {"x-goog-api-key": "g1"} and google[2]["input"] == "text"
    assert second[1] == {"x-goog-api-key": "g2"}
    assert clef[0].endswith("/acc/ai/run/@cf/cloudflare/clef-2")
    assert (clef[2]["model"], clef[2]["state"]) == ("clef-2", "text")
    assert jev[0] == "https://proxy.invalid/x"
    assert jev[1] == {"Authorization": "Bearer j1"}
    assert not any(call[3] for call in calls), "a key must not follow a redirect"


def test_the_answer_of_cloudflare_is_packed_once_more(sent):
    sent(Reply({"result": {"answers": ANSWERS}, "success": True}))
    assert decide(CLEF, "text", QUESTIONS)["ok"].value == 0.9


@pytest.mark.parametrize(
    "key, bad",
    [
        ("ok", {"noul": 1.4}),
        ("ok", {"noul": "yes"}),
        ("ok", {}),
        ("team", {"choice": "c", "probabilities": {"a": 1.0}}),
        ("team", {"choice": "a", "probabilities": {"c": 1.0}}),
        ("level", {"score": 7, "probabilities": {"0": 1.0}}),
        ("level", None),
    ],
)
def test_an_answer_that_we_did_not_offer_is_never_believed(sent, key, bad):
    sent(Reply({"answers": {**ANSWERS, key: bad}}))
    with pytest.raises(LLMError, match="missing or not allowed"):
        decide(GOOGLE, "text", QUESTIONS)


def test_a_missing_answer_is_an_error(sent):
    sent(Reply({"answers": {"ok": ANSWERS["ok"]}}))
    with pytest.raises(LLMError):
        decide(GOOGLE, "text", QUESTIONS)


def test_a_refusal_keeps_its_status(sent):
    sent(Reply({"error": "no"}, 403))
    with pytest.raises(LLMError) as error:
        decide(CLEF, "text", QUESTIONS)
    assert error.value.status == 403


def test_a_broken_connection_does_not_show_the_address(sent):
    sent(requests.ConnectionError("https://api/accounts/acc/ai/run"))
    with pytest.raises(LLMError) as error:
        decide(CLEF, "text", QUESTIONS)
    assert "acc/" not in str(error.value)


@pytest.mark.parametrize(
    "error, slow",
    [
        (requests.ConnectTimeout("x"), False),
        (requests.ConnectionError("x"), False),
        (requests.ReadTimeout("x"), True),
    ],
)
def test_only_a_model_that_does_not_answer_is_slow(sent, error, slow):
    """A connection that never opens says nothing about the model."""
    sent(error)
    with pytest.raises(LLMError) as failed:
        decide(GOOGLE, "text", QUESTIONS)
    assert failed.value.slow is slow
    assert kind_of(failed.value) == (SLOW if slow else BROKEN)


def test_without_a_key_nothing_is_sent(sent, monkeypatch):
    calls = sent(Reply({}))
    monkeypatch.delenv("GOOGLE_API_KEY")
    with pytest.raises(LLMError, match="GOOGLE_API_KEY is not set"):
        decide(GOOGLE, "text", QUESTIONS)
    assert not calls


# -------------------------------------------------------------------- the list


def known(model, state=TRUSTED, provider="GOOGLE"):
    return Known(provider, model, state, 1.0, "2026-12-26: test")


def test_one_line_is_one_model_and_any_line_can_go():
    all_ = (known("a"), known("b", DEAD), known("c", NOT_TRUSTED))
    lines = as_text(all_).splitlines()
    assert read("\n".join(lines)) == all_
    for i in range(3):
        assert read("\n".join(lines[:i] + lines[i + 1 :])) == all_[:i] + all_[i + 1 :]
    assert read("") == ()


@pytest.mark.parametrize("line", ["{", "{}", as_text([known("a", "good")])])
def test_a_broken_line_of_the_list_is_named(line):
    with pytest.raises(ValueError, match="line 1"):
        read(line)


def test_the_trusted_ones_come_first_and_no_dead_one():
    found = working((known("a", NOT_TRUSTED), known("b", DEAD), known("c")))
    assert [m.model for m in found] == ["c", "a"]


def test_a_decision_model_is_in_no_chat_route():
    ids = {k.model for k in DECISION_MODELS}
    assert not ids & {t.model for t in CHAIN}
    by_name = {t.name: t for t in CHAIN}
    for route in routes.ROUTES.values():
        assert not ids & {by_name[n].model for n in route.tiers}
