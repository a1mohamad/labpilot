"""The weekly check of the decision models: the words of the chat models, own test."""

from __future__ import annotations

import time

import pytest

from labpilot.llm.decisions.client import Answer
from labpilot.llm.decisions.models import DEAD, NOT_TRUSTED, TRUSTED, Known
from labpilot.llm.errors import LLMError
from scripts.routing import decision_check as C
from scripts.routing.calls import ACCOUNT, BROKEN, EMPTY, OK, QUOTA, REFUSED, UNKNOWN
from scripts.routing.names import DECISION, why_skip
from tests.unit.routing.fakes import empty, report, result

DAY = "2026-12-26"
FULL = tuple(f"case {i + 1}" for i in range(len(C.CASES)))


def known(model="d-1", state=TRUSTED, provider="GOOGLE"):
    return Known(provider, model, state, 1.0, "2026-12-01: test")


def lists(*ids, provider="GOOGLE"):
    return [report(provider, ("x",), decisions=frozenset(ids))]


def test_of(name, *kinds):
    return {name: [result(name, k, s) for k, s in zip(kinds, FULL, strict=False)]}


test_of.__test__ = False
NAME = known().name


def conclude(reports, results, have=(), data=None, refused=()):
    return C.conclude(reports, results, data or empty(), DAY, set(refused), have)


def states(out):
    return {k.model: k.state for k in out.models}


# ------------------------------------------------------------------- the test


def test_a_call_is_good_only_when_every_answer_is_right(monkeypatch):
    model = known().decision_model

    def answers(wrong=""):
        def fake(model, text, questions, timeout):
            case = next(c for c in C.CASES if c[0] == text)
            out = {}
            for key, right in case[2].items():
                value = (
                    {True: 0.95, False: 0.03}[right]
                    if right in (True, False)
                    else right
                )
                if key == wrong:
                    value = {True: 0.2, False: 0.9}.get(right, "java")
                out[key] = Answer(questions[key]["type"], value)
            return out

        return fake

    monkeypatch.setattr(C, "decide", answers())
    assert [C.ask(model, i).kind for i in range(len(C.CASES))] == [OK] * len(C.CASES)
    monkeypatch.setattr(C, "decide", answers("plane"))
    assert C.ask(model, 0).kind == EMPTY
    assert "plane" in C.ask(model, 0).why


@pytest.mark.parametrize(
    "error, kind",
    [
        (LLMError("x HTTP 403: not available on the free plan", status=403), REFUSED),
        (LLMError("x HTTP 429: too many", status=429), QUOTA),
        (LLMError("x HTTP 401: api key", status=401), ACCOUNT),
        (LLMError("x: an answer is missing or not allowed: {}"), EMPTY),
    ],
)
def test_a_failure_has_the_words_of_the_chat_calls(monkeypatch, error, kind):
    def fail(*args, **kwargs):
        raise error

    monkeypatch.setattr(C, "decide", fail)
    assert C.ask(known().decision_model, 0).kind == kind


def test_three_calls_go_to_three_google_keys_and_a_refusal_ends_the_test():
    asked = []

    def ask(model, case):
        asked.append((model.provider, model.key))
        return result(model.name, REFUSED if model.provider == "CLOUDFLARE" else OK)

    models = [known().decision_model, known("c", provider="CLOUDFLARE").decision_model]
    C.ask_all(models, ask, wait=0)
    assert len({key for p, key in asked if p == "GOOGLE"}) == 3
    assert sum(p == "CLOUDFLARE" for p, _ in asked) == 1


def test_a_broken_connection_is_asked_once_more():
    kinds = iter([BROKEN, OK, OK, OK])
    found = C.ask_all(
        [known().decision_model], lambda m, c: result(m.name, next(kinds)), wait=0
    )
    assert [r.kind for r in found[NAME]] == [OK, OK, OK]


def test_a_model_that_never_answers_does_not_stop_the_job():
    started = time.monotonic()
    found = C.ask_all(
        [known().decision_model], lambda m, c: time.sleep(30), limit=0.2, wait=0
    )
    assert time.monotonic() - started < 5
    assert found[NAME][0].kind == UNKNOWN


# ------------------------------------------------------------ who is asked


def test_new_ones_of_the_lists_are_asked_and_refused_ones_are_not():
    def ask(refused=(), have=()):
        found = C.to_ask(lists("d-1", "d-2"), set(refused), have, lambda m: True)
        return [m.model for m in found]

    assert ask() == ["d-1", "d-2"]
    assert ask(refused=["DECISION GOOGLE d-2"]) == ["d-1"]
    assert ask(have=(known("d-1"),)) == ["d-1", "d-2"]


def test_a_dead_one_is_asked_only_when_it_is_listed_again():
    dead = (known("d-1", DEAD),)
    assert not C.to_ask(lists(), set(), dead, lambda m: True)
    assert C.to_ask(lists("d-1"), set(), dead, lambda m: True)


def test_without_its_key_a_model_is_left_alone():
    jev = known("jev", provider="NETLIFY")
    assert not C.to_ask(lists(), set(), (jev,), lambda m: False)
    out = conclude(lists(), {}, (jev,))
    assert out.models == (jev,) and not out.rows and not out.changed


# --------------------------------------------------------------- what follows


def test_a_new_one_needs_three_good_calls_of_three():
    good = conclude(lists("d-1"), test_of(NAME, OK, OK, OK))
    assert states(good) == {"d-1": TRUSTED} and good.changed
    assert good.data["offered"] == {"DECISION GOOGLE d-1": 1}
    for kinds in ((OK, OK, EMPTY), (OK, OK), (REFUSED,), (QUOTA,)):
        out = conclude(lists("d-1"), test_of(NAME, *kinds))
        assert not out.models and not out.changed and not out.data["offered"]


def test_a_refused_one_is_never_added():
    out = conclude(
        lists("d-1"), test_of(NAME, OK, OK, OK), refused=["DECISION GOOGLE d-1"]
    )
    assert not out.models


def test_gone_and_refused_is_dead_and_either_alone_is_not():
    have = (known(),)
    assert states(conclude(lists(), test_of(NAME, REFUSED), have))["d-1"] == DEAD
    assert states(conclude(lists(), test_of(NAME, OK), have))["d-1"] == TRUSTED
    listed = conclude(lists("d-1"), test_of(NAME, REFUSED), have)
    assert states(listed)["d-1"] == TRUSTED
    unknown = [report("GOOGLE", None)]
    out = conclude(unknown, test_of(NAME, REFUSED), have)
    assert states(out)["d-1"] == TRUSTED


def test_too_many_gone_at_once_are_not_believed():
    have = tuple(known(f"d-{i}") for i in range(4))
    results = {}
    for k in have[:2]:
        results |= test_of(k.name, REFUSED)
    assert set(states(conclude(lists(), results, have)).values()) == {TRUSTED}


def test_a_dead_one_comes_back_with_three_good_calls():
    have = (known(state=DEAD),)
    out = conclude(lists("d-1"), test_of(NAME, OK, OK, OK), have)
    assert states(out)["d-1"] == TRUSTED and out.rows[0].label == "BACK"
    out = conclude(lists("d-1"), test_of(NAME, OK, OK, EMPTY), have)
    assert states(out)["d-1"] == DEAD


def test_trust_goes_after_two_bad_weeks_and_comes_back_after_two_good_ones():
    def weeks(*goods):
        return {
            **empty(),
            "sittings": {
                NAME: [
                    {"day": f"2026-12-{5 + i:02}", "calls": dict.fromkeys(FULL, g)}
                    for i, g in enumerate(goods)
                ]
            },
        }

    bad = test_of(NAME, EMPTY, EMPTY, EMPTY)
    assert states(conclude(lists("d-1"), bad, (known(),)))["d-1"] == TRUSTED
    out = conclude(lists("d-1"), bad, (known(),), weeks(None))
    assert states(out)["d-1"] == NOT_TRUSTED
    flaky = (known(state=NOT_TRUSTED),)
    good = test_of(NAME, OK, OK, OK)
    assert states(conclude(lists("d-1"), good, flaky))["d-1"] == NOT_TRUSTED
    assert states(conclude(lists("d-1"), good, flaky, weeks(1.0)))["d-1"] == TRUSTED


# ------------------------------------------------------- never a chat model


@pytest.mark.parametrize(
    "model_id",
    ["gemini-decision-3", "@cf/cloudflare/clef-3", "typesafe/jev-1.16", "x/decider-1"],
)
def test_a_decision_model_is_never_a_new_chat_model(model_id):
    assert DECISION.search(model_id)
    assert "decision" in why_skip(model_id)


def test_the_router_of_jev_is_a_chat_model():
    assert not DECISION.search("typesafe/jev-router")


def test_the_day_in_a_line_is_the_day_of_the_last_good_test():
    """It said "2026-12-24: 3 of 3 tests right" for weeks after new tests."""
    good = test_of(NAME, OK, OK, OK)
    out = conclude(lists("d-1"), good, [known()])
    assert out.models[0].why.startswith(DAY) and not out.changed
    bad = test_of(NAME, OK, EMPTY, OK)
    out = conclude(lists("d-1"), bad, [known()])
    assert out.models[0].why == "2026-12-01: test"
