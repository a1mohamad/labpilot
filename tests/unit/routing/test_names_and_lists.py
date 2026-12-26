"""An unknown name is never guessed, and a list we cannot read never says GONE."""

from __future__ import annotations

import time

import pytest
import requests

from labpilot.llm.registry import CHAIN
from labpilot.llm.registry.added import ADDED
from labpilot.llm.registry.state import model_name
from scripts.routing import free_lists as L
from scripts.routing.names import clean, family_of, family_of_id, why_skip
from tests.unit.routing.fakes import listing, tier

KILO = next(s for s in L.SOURCES if s.provider == "KILO")

# These two names say "DeepSeek V4 Flash" and their id is the 0731 build.
OLD_NAMES = ("DeepSeek V4 Flash (Kilo)", "DeepSeek V4 Flash")


def test_the_name_and_the_id_of_every_tier_lead_to_the_same_family():
    wrong = []
    added = {m.name for m in ADDED}
    for t in CHAIN:
        if model_name(t.name) in added:  # its family stands in its own line
            continue
        by_name, by_id = family_of(t.name), family_of_id(t.model)
        if by_name is None or by_id is None:
            wrong.append((t.name, t.model, by_name, by_id))
        elif by_name[0].removesuffix(" Groq") != by_id and t.name not in OLD_NAMES:
            wrong.append((t.name, t.model, by_name, by_id))
    assert not wrong


@pytest.mark.parametrize(
    "model_id",
    [
        "deepseek/deepseek-v4.1-flash-1214-free",
        "deepseek-v4.1-flash-1214:free",
        "deepseek-v4.1-flash-cheap:free",
        "@cf/deepseek-ai/deepseek-v4.1-flash-1017",
    ],
)
def test_the_names_of_one_model_are_joined(model_id):
    assert family_of_id(model_id) == "DeepSeek V4.1 Flash"


@pytest.mark.parametrize(
    "model_id",
    [
        "deepseek-v5-flash:free",
        "glm-5.9:free",
        "mistral-6-nano:free",
        "thinkingmachines/inkling-3-small:free",
        "gemini-5-helium",
        "new-thing",
    ],
)
def test_a_name_that_no_rule_knows_is_never_guessed(model_id):
    assert family_of_id(model_id) is None
    assert why_skip(model_id) is None, "a person has to see it"


def test_a_model_that_cloudflare_sells_only_on_the_paid_plan_is_skipped():
    for name in ("deepseek-ai/deepseek-v4.1-flash-1214", "zai-org/glm-5.3"):
        assert "paid" in why_skip(f"@cf/{name}")
    assert why_skip("z-ai/glm-5.3:free") is None, "OpenRouter gives it for free"


def test_clean_takes_away_only_what_a_provider_adds():
    assert clean("z-ai/glm-5.3-flash-free") == "glm-5.3-flash"
    assert clean("deepseek/deepseek-v4-flash-0731free:free") == "deepseek-v4-flash-0731"


@pytest.mark.parametrize(
    "model_id",
    ["openai/whisper", "llama-3.2-3b-instruct:free", "openrouter/free", "x-image-2"],
)
def test_tiny_sound_picture_and_router_ids_are_skipped(model_id):
    assert why_skip(model_id)


def test_the_active_part_of_a_big_model_does_not_make_it_small():
    assert why_skip("qwen4-35b-a3b:free") is None


# ------------------------------------------------------------------ the lists


class Reply:
    def __init__(self, body, status=200):
        self.status_code, self._body = status, body

    def json(self):
        if isinstance(self._body, Exception):
            raise self._body
        return self._body


def answering(monkeypatch, *replies):
    """requests.get gives these one after the other. Returns the count of calls."""
    monkeypatch.setenv("KILO_API_KEY", "test")
    monkeypatch.setattr(L.time, "sleep", lambda s: None)
    left, asked = list(replies), []

    def get(url, headers, timeout):
        asked.append(timeout)
        reply = left.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(L.requests, "get", get)
    return asked


FREE = {"data": [{"id": "a:free", "pricing": {"prompt": "0"}}]}
PAID = {"data": [{"id": "a", "pricing": {"prompt": "0.1"}}]}


@pytest.mark.parametrize(
    "replies, times",
    [
        ([requests.ConnectionError(), requests.ConnectionError()], 2),
        ([Reply({}, 503), Reply({}, 503)], 2),
        ([Reply({}, 401)], 1),
        ([Reply(ValueError("not JSON"))], 1),
        ([Reply({"other": []})], 1),
        ([Reply({"data": []})], 1),
        ([Reply(PAID)], 1),
    ],
    ids=["broken", "5xx", "401", "no JSON", "other shape", "empty", "nothing is free"],
)
def test_a_list_that_cannot_be_read_is_unknown(monkeypatch, replies, times):
    asked = answering(monkeypatch, *replies)
    ids, why = L.read_list(KILO)

    assert ids is None and why
    assert len(asked) == times


def test_a_list_is_read_again_after_one_broken_connection(monkeypatch):
    answering(monkeypatch, requests.ConnectionError(), Reply(FREE))
    found, why = L.read_list(KILO)
    assert (found.ids, why) == ({"a:free"}, "")


def test_the_calls_a_day_arrive_only_from_the_provider_that_states_them(monkeypatch):
    body = {"data": [{"id": "a:free", "limit": 70}]}
    lite = next(s for s in L.SOURCES if s.provider == "LITEROUTER")
    for source, calls in ((lite, 70), (KILO, None)):
        monkeypatch.setenv(f"{source.provider}_API_KEY", "test")
        answering(monkeypatch, Reply(body))
        found, _ = L.read_list(source)
        assert found.facts["a:free"].calls_a_day == calls


def test_an_unknown_list_takes_no_model_away():
    ours = [tier("A", model="a:free")]
    report = L.compare(KILO, None, "no connection", ours, ())

    assert report.ids is None
    assert report.gone == report.back == report.new == ()


def test_gone_back_and_new():
    ours = [tier("A", model="a"), tier("B", model="b"), tier("C", model="c")]
    report = L.compare(KILO, listing("a", "c", "zeta-9"), "", ours, ("C",))

    assert (report.gone, report.back, report.new) == (("B",), ("C",), ("zeta-9",))


def test_a_list_that_never_comes_is_unknown_and_the_others_are_read():
    def read(source):
        if source.provider == "KILO":
            time.sleep(30)
        return listing("x"), ""

    started = time.monotonic()
    reports = {r.provider: r for r in L.read_all([], (), read=read, limit=0.5)}

    assert time.monotonic() - started < 5
    assert reports["KILO"].ids is None
    assert reports["GROQ"].ids == {"x"}


def test_every_provider_of_the_chain_has_a_list():
    providers = {s.provider for s in L.SOURCES}
    assert {L.provider_key(t) for t in CHAIN} <= providers


def test_the_public_list_of_cline_gets_no_key(monkeypatch):
    sent = []

    def get(url, headers, timeout):
        sent.append(headers)
        return Reply({"free": [{"id": "x"}], "clinePass": [{"id": "paid"}]})

    monkeypatch.setattr(L.requests, "get", get)
    cline = next(s for s in L.SOURCES if s.provider == "CLINE")

    found, why = L.read_list(cline)
    assert (found.ids, why) == ({"x"}, "")
    assert sent == [{}]


def test_another_name_of_a_model_that_we_have_is_not_new():
    found = L.Listing(
        frozenset({"zeta-9", "zeta-latest-x"}),
        {"zeta-latest-x": L.Facts(1000, 100, ("zeta-9",))},
    )
    report = L.compare(KILO, found, "", [tier("A", model="zeta-9")], ())
    assert report.new == () and "another name" in report.skipped["zeta-latest-x"]


def test_google_names_its_decision_models_by_the_method_and_not_as_chat():
    body = {
        "models": [
            {"name": "models/a", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/b-1", "supportedGenerationMethods": ["createDecision"]},
            {"name": "models/without-methods"},
        ]
    }
    found = L.listing(body, L.google_ids)
    assert (found.ids, found.decisions) == ({"a"}, {"b-1"})


def test_a_priced_decision_model_is_not_offered():
    paid = {"id": "x/decider-1", "pricing": {"prompt": "0.1"}}
    free = {"id": "x/decider-2", "pricing": {"prompt": "0"}}
    found = L.listing({"data": [paid, free]}, L.free_ids)
    assert found.decisions == {"x/decider-2"} and not found.ids


@pytest.mark.parametrize(
    "listed, new",
    [
        (("zeta-9:free", "zeta-9-thinking:free"), ("zeta-9:free",)),
        (("zeta-9-thinking:free",), ("zeta-9-thinking:free",)),
        (("zeta-9:free", "zeta-9-thinking-cheap:free"), ("zeta-9:free",)),
        (("zeta-9-cheap:free", "zeta-9-thinking-cheap:free"), ("zeta-9-cheap:free",)),
        (("x/zeta-9", "x/zeta-9-thinking"), ("x/zeta-9",)),
        (
            ("zeta-8:free", "zeta-9-thinking:free"),
            ("zeta-8:free", "zeta-9-thinking:free"),
        ),
        (("zeta-9-unrestricted-thinking:free",), ()),
        (("zeta-9-abliterated:free",), ()),
    ],
)
def test_a_thinking_model_is_skipped_only_beside_its_normal_version(listed, new):
    """D198, a rule of the user: no strong model may be hidden by its name."""
    assert L.compare(KILO, listing(*listed), "", [], ()).new == new


def test_a_thinking_model_whose_normal_version_we_only_had_is_new():
    ours = [tier("A", model="zeta-9:free")]
    report = L.compare(KILO, listing("zeta-9-thinking:free"), "", ours, ())
    assert report.new == ("zeta-9-thinking:free",) and report.gone == ("A",)


def test_a_thinking_model_has_the_family_of_its_normal_version():
    assert family_of_id("glm-5.4-thinking-cheap:free") == "GLM-5.4"


def test_the_same_offer_with_another_ending_is_not_new_a_week_later():
    """Kilo lists "x/zeta-9" and "x/zeta-9:free". The first week adds one of them."""
    both = listing("x/zeta-9", "x/zeta-9:free")
    ours = [tier("A", model="x/zeta-9:free")]
    assert L.compare(KILO, both, "", ours, ()).new == ()
    # ours has left the list: then the other id is a new offer
    left = L.compare(KILO, listing("x/zeta-9"), "", ours, ())
    assert left.new == ("x/zeta-9",) and left.gone == ("A",)
