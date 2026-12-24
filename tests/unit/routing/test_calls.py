"""No test call may block the job, and only the model's own faults count against it."""

from __future__ import annotations

import socket
import threading
import time

import pytest
import requests

from labpilot.llm import _health
from labpilot.llm._allowance import allowance_key
from labpilot.llm.errors import LLMError
from labpilot.llm.registry import CHAIN
from scripts.routing import calls
from scripts.routing.calls import (
    ACCOUNT,
    BROKEN,
    EMPTY,
    ERROR,
    LOCAL,
    OK,
    OVERLOAD,
    QUOTA,
    REFUSED,
    SLOW,
    UNKNOWN,
    Job,
    Limits,
    Result,
    Run,
)
from scripts.routing.speed_check import Log
from tests.unit.routing.fakes import tier

FAST = Limits(retry_wait=0.0)


def broken_error() -> LLMError:
    error = LLMError("t: request failed")
    error.__cause__ = requests.exceptions.SSLError("eof")
    return error


def go(jobs, answers, limits=FAST, known=lambda tier, size: None):
    """Run `jobs` where answers(name, size) gives a kind. Returns (results, asked)."""
    asked = []

    def ask(tier, size, stop, limits):
        asked.append((tier.name, size))
        kind = answers(tier.name, size)
        return Result(tier.name, size, kind, 1.0, again=kind == OVERLOAD)

    run = Run(lambda t, r: None, limits, known=known, ask=ask, gap=lambda t: 0.0)
    return run.go(jobs), asked


@pytest.mark.parametrize(
    "error, kind",
    [
        (LLMError("no answer piece after 20s", retryable=False, slow=True), SLOW),
        (broken_error(), BROKEN),
        (LLMError("t: returned an empty answer"), EMPTY),
        (LLMError("the stream ended before the answer did"), EMPTY),
        (LLMError("t: KILO_API_KEY is not set", retryable=False), LOCAL),
        (LLMError("t HTTP 429: per day", status=429), QUOTA),
        (LLMError("t HTTP 503: busy", status=503), OVERLOAD),
        (LLMError("t HTTP 404: no such model", status=404), REFUSED),
        (LLMError("t HTTP 410: gone", status=410), REFUSED),
        # Routeway writes "this API key" in the text of a model that is gone
        (LLMError("HTTP 404: not available to this API key", status=404), REFUSED),
        (LLMError("HTTP 402: insufficient_credits", status=402), REFUSED),
        # OrcaRouter's spent day is a 402, LiteRouter's "one at a time" a 403
        (LLMError("HTTP 402: free_quota_exhausted", status=402), QUOTA),
        (LLMError("HTTP 403: Too many concurrent requests", status=403), QUOTA),
        (LLMError("HTTP 403: not available or misspelled", status=403), REFUSED),
        (LLMError("HTTP 403: Model x was removed on 2026-12-25", status=403), REFUSED),
        # 2026-12-23: every LiteRouter model said this
        (LLMError("HTTP 403: Account verification required", status=403), ACCOUNT),
        (LLMError("HTTP 401: bad key", status=401), ACCOUNT),
        (LLMError("HTTP 400: No model found: x:free", status=400), REFUSED),
        (LLMError("HTTP 400: temperature is wrong", status=400), ERROR),
    ],
)
def test_what_a_failed_call_says(error, kind):
    assert calls.kind_of(error) == kind


def test_a_broken_connection_and_an_account_never_count_against_a_model():
    for kind in (BROKEN, QUOTA, ACCOUNT, LOCAL, UNKNOWN):
        assert kind not in calls.MODEL_FAILED
    assert not calls.MODEL_FAILED & calls.SAYS_NOTHING


@pytest.mark.parametrize("kind, times", [(BROKEN, 2), (OVERLOAD, 2)])
def test_a_broken_connection_and_a_5xx_are_asked_once_more(kind, times):
    _, asked = go([Job(tier("A"))], lambda n, s: kind)
    assert len(asked) == times


@pytest.mark.parametrize("kind", [EMPTY, SLOW, REFUSED, QUOTA, ACCOUNT, ERROR, LOCAL])
def test_nothing_else_is_asked_again(kind):
    _, asked = go([Job(tier("A"))], lambda n, s: kind)
    assert len(asked) == 1


@pytest.mark.parametrize(
    "error, seconds, again",
    [
        (LLMError("HTTP 503", status=503), 2, True),
        (LLMError("HTTP 500", status=500), 2, True),
        (LLMError("an empty answer"), 2, True),
        (LLMError("HTTP 503", status=503), 30, False),  # it came late
        (LLMError("HTTP 503", status=503, retry_after=60), 2, False),
        (LLMError("HTTP 429", status=429), 2, False),
        (LLMError("HTTP 403", status=403), 2, False),
        (LLMError("no first piece", retryable=False, slow=True), 2, False),
    ],
)
def test_the_test_asks_again_when_the_app_would(error, seconds, again):
    """D198: a call is good when LabPilot would have had its answer."""
    assert calls.the_app_asks_again(error, seconds) is again


def test_a_failure_of_the_first_try_is_no_failure_when_the_second_is_good():
    kinds = iter([OVERLOAD, OK])
    results, asked = go([Job(tier("A"))], lambda n, s: next(kinds))
    assert [r.kind for r in results["A"]] == [OK] and len(asked) == 2


def test_an_empty_answer_is_a_failed_call(monkeypatch):
    class Empty:
        name, api_key_env, context_window = "A", "KILO_API_KEY", 50_000
        max_input_tokens, max_output_tokens = None, 8_000

        def complete(self, prompt, max_tokens):
            from labpilot.llm.contracts import LLMResult

            return LLMResult(text="  ", model="m", tier=0, finish_reason="stop")

    assert calls.ask(Empty(), "100", 5, FAST).kind == EMPTY


def test_three_failures_in_a_row_stop_the_provider_and_the_rest_is_unknown():
    jobs = [Job(tier(n)) for n in "ABCDE"]
    results, asked = go(jobs, lambda n, s: SLOW)

    assert [n for n, _ in asked] == ["A", "B", "C"]
    assert [results[n][0].kind for n in "DE"] == [UNKNOWN, UNKNOWN]


def test_a_good_call_starts_the_count_again():
    jobs = [Job(tier(n)) for n in "ABCDE"]
    _, asked = go(jobs, lambda n, s: OK if n == "C" else SLOW)
    assert len(asked) == 5


def test_a_refusal_that_we_expect_does_not_stop_the_provider():
    jobs = [Job(tier(n), expect_refusal=True) for n in "ABCDE"]
    results, asked = go(jobs, lambda n, s: REFUSED)

    assert len(asked) == 5
    assert all(r[0].kind == REFUSED for r in results.values())


def test_one_provider_that_fails_does_not_stop_another():
    bad = [Job(tier(f"bad {i}", key="GROQ_API_KEY")) for i in range(5)]
    good = [Job(tier(f"good {i}")) for i in range(5)]
    results, _ = go([*bad, *good], lambda n, s: SLOW if "bad" in n else OK)
    assert all(results[j.tier.name][0].ok for j in good)


def test_a_refused_account_stops_the_provider_at_once():
    results, asked = go([Job(tier(n)) for n in "ABC"], lambda n, s: ACCOUNT)

    assert len(asked) == 1
    assert calls.ACCOUNT_REFUSED in results["B"][0].why
    assert results["B"][0].kind == UNKNOWN


def test_a_stopped_provider_does_not_rest_for_models_it_never_asks():
    def ask(tier, size, stop, limits):
        return Result(tier.name, size, ACCOUNT, 0.1)

    run = Run(lambda t, r: None, FAST, ask=ask, gap=lambda t: 1.0)
    started = time.monotonic()
    run.go([Job(tier(str(i))) for i in range(30)])
    assert time.monotonic() - started < 1.0


def google(name, n, model="gemini-x"):
    key = "GOOGLE_API_KEY" + (f"_{n}" if n > 1 else "")
    return tier(name, key=key, model=model, quota_pool=f"{key}:{model}")


def spread(kinds, model="gemini-x"):
    """A job on six keys whose calls give `kinds`. Returns (results, keys asked)."""
    keys = [google(f"G (key {n})" if n > 1 else "G", n, model) for n in range(1, 7)]
    left, asked = list(kinds), []

    def ask(tier, size, stop, limits):
        asked.append(tier.api_key_env)
        return Result(tier.name, size, left.pop(0), 1.0)

    run = Run(lambda t, r: None, FAST, ask=ask, gap=lambda t: 0.0)
    job = Job(keys[0], calls.FULL, keys=calls.on_every_key(keys[0], keys, 2))
    return run.go([job])["G"], asked


def test_each_call_of_a_google_model_goes_to_the_next_key():
    results, asked = spread([OK] * 5)

    assert asked == [f"GOOGLE_API_KEY_{n}" for n in (3, 4, 5, 6)] + ["GOOGLE_API_KEY"]
    assert {r.name for r in results} == {"G"}, "the sitting belongs to the model"


def test_all_five_calls_of_a_google_model_are_made_also_when_it_is_busy():
    results, asked = spread([SLOW] * 5)
    assert len(results) == 5 and len(set(asked)) == 5


@pytest.mark.parametrize("kind", [QUOTA, ACCOUNT])
def test_a_spent_or_refused_key_does_not_end_the_test_of_the_model(kind):
    results, asked = spread([kind, OK, OK, OK, OK])
    assert len(set(asked)) == 5
    assert [r.kind for r in results] == [kind, OK, OK, OK, OK]


def test_a_busy_gemini_model_does_not_stop_the_other_google_models():
    jobs = [Job(google(n, 1, model=n.lower()), calls.QUICK) for n in "ABCDEF"]
    _, asked = go(jobs, lambda n, s: SLOW)
    assert len(asked) == 6


def test_a_strong_gemini_model_gets_more_time_for_a_short_call():
    stops = []

    def ask(tier, size, stop, limits):
        stops.append(round(stop))
        return Result(tier.name, size, OK, 0.0)

    jobs = [Job(tier("A")), Job(google("G", 1), patient=True)]
    Run(lambda t, r: None, ask=ask).go(jobs)
    assert sorted(stops) == [60, 120]


def test_two_failed_sizes_end_the_test_of_a_model():
    _, asked = go([Job(tier("A"), calls.FULL)], lambda n, s: EMPTY)
    assert len(asked) == 2


def test_the_other_sizes_are_asked_only_when_the_short_one_fails():
    job = Job(tier("A"), ("100",), if_bad=("200", "500"))
    _, good = go([job], lambda n, s: OK)
    _, bad = go([job], lambda n, s: EMPTY if s == "100" else OK)

    assert [s for _, s in good] == ["100"]
    assert [s for _, s in bad] == ["100", "200", "500"]


def test_a_known_result_is_not_asked_again():
    before = Result("A", "100", OK, 3.0)
    results, asked = go(
        [Job(tier("A"))], lambda n, s: ERROR, known=lambda t, size: before
    )
    assert not asked and results["A"] == [before]


def test_a_second_run_repeats_only_what_said_nothing_and_can_change(tmp_path):
    path = tmp_path / "log.jsonl"
    first = Log(path)
    for name, kind in (("A", OK), ("B", EMPTY), ("C", BROKEN), ("D", ACCOUNT)):
        first.record(tier(name), Result(name, "100", kind, 1.0))
    second = Log(path)

    assert [bool(second.known(tier(n), "100")) for n in "ABCD"] == [1, 1, 0, 0]
    assert not Log(path, again=True).known(tier("A"), "100")


def test_a_job_over_its_time_leaves_the_rest_unknown():
    def slow_call(tier, size, stop, limits):
        time.sleep(0.4)
        return Result(tier.name, size, OK, 0.4)

    limits = Limits(job=1.5, retry_wait=0)
    run = Run(lambda t, r: None, limits, ask=slow_call, gap=lambda t: 0.0)
    started = time.monotonic()
    results = run.go([Job(tier(f"{i}")) for i in range(20)])

    assert time.monotonic() - started < 4
    assert results["0"][0].ok
    assert results["19"][0].kind == UNKNOWN


def test_no_provider_has_a_time_limit_of_its_own():
    """D191: each provider may use the whole job, LiteRouter and the others alike."""
    clocks = [calls.Provider(n, Limits(), 0.0).ends for n in ("LITEROUTER", "GROQ")]
    assert clocks == [Limits().job] * 2


def test_no_call_starts_in_the_last_second_of_the_job():
    results, asked = go([Job(tier("A"))], lambda n, s: OK, Limits(job=0.9))
    assert not asked and results["A"][0].kind == UNKNOWN


def test_no_call_gets_more_time_than_the_job_has_left():
    stops = []

    def ask(tier, size, stop, limits):
        stops.append(stop)
        return Result(tier.name, size, OK, 0.0)

    Run(lambda t, r: None, Limits(job=7), ask=ask).go([Job(tier("A"))])
    assert stops[0] <= 7


def test_a_call_cut_by_the_clock_of_the_job_is_not_the_fault_of_the_model():
    limits = Limits(job=7, retry_wait=0)
    results, _ = go([Job(tier("A"))], lambda n, s: SLOW, limits)
    assert results["A"][0].kind == UNKNOWN


def test_the_whole_job_ends_even_when_a_call_never_does():
    def never(tier, size, stop, limits):
        time.sleep(60)

    run = Run(lambda t, r: None, Limits(job=-4.5), ask=never, gap=lambda t: 0)
    # The net under every clock: wait 0.5 s for the lanes, then go on without them.
    lane = Run._lane
    run._lane = lambda *a: time.sleep(60)  # a lane that ignores its own clock
    started = time.monotonic()
    results = run.go([Job(tier("A"))])

    assert lane is Run._lane
    assert time.monotonic() - started < 5
    assert results["A"][0].kind == UNKNOWN


def test_a_provider_stops_when_90_percent_of_its_allowance_is_used():
    metered = [tier(n, quota_pool="POOL") for n in "ABC"]

    def ask(tier, size, stop, limits):
        # what labpilot/llm/_allowance.py does with x-th-free-used-pct: 93
        _health.rest(allowance_key("POOL"), _health.QUOTA, 1000)
        return Result(tier.name, size, OK, 1.0)

    try:
        run = Run(lambda t, r: None, FAST, ask=ask, gap=lambda t: 0.0)
        results = run.go([Job(t) for t in metered])
    finally:
        _health.forget()

    assert results["A"][0].ok
    assert "90%" in results["B"][0].why and results["B"][0].kind == UNKNOWN


def test_every_result_is_recorded_when_it_is_known():
    seen = []

    def ask(tier, size, stop, limits):
        assert len(seen) == int(tier.name)  # the ones before are written already
        return Result(tier.name, size, OK, 1.0)

    run = Run(lambda t, r: seen.append(r), FAST, ask=ask, gap=lambda t: 0.0)
    run.go([Job(tier(str(i))) for i in range(4)])
    assert len(seen) == 4


def test_no_tier_waits_longer_than_10_seconds_to_connect():
    assert all(t.timeout[0] <= 10 for t in CHAIN)


def test_no_prompt_is_too_long_for_its_own_model():
    for t in CHAIN:
        for size in calls.SIZES:
            prompt = calls.prompt_of(calls.tokens_for(t, size))
            t._check_fits(prompt, min(calls.MAX_TOKENS, t.max_output_tokens))


# ------------------------------------------------- a real call that never ends


class Endless:
    """A local server that answers 200 and then sends `line` for ever."""

    def __init__(self, content_type: str, line: bytes) -> None:
        self.closed = threading.Event()
        self._line = line
        self._head = (
            f"HTTP/1.1 200 OK\r\nContent-Type: {content_type}\r\n"
            "Connection: close\r\n\r\n"
        ).encode()
        self._socket = socket.create_server(("127.0.0.1", 0))
        self.port = self._socket.getsockname()[1]
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self) -> None:
        connection, _ = self._socket.accept()
        with connection:
            connection.recv(65536)
            try:
                connection.sendall(self._head)
                while True:
                    connection.sendall(self._line)
                    time.sleep(0.05)
            except OSError:
                self.closed.set()


@pytest.mark.parametrize(
    "content_type, line",
    [
        ("text/event-stream", b": keep-alive\n\n"),
        ("text/event-stream", b'data: {"choices":[{"delta":{"content":"a"}}]}\n\n'),
        ("application/json", b" "),
    ],
    ids=["keep-alive lines", "an answer without an end", "a plain body"],
)
def test_a_call_that_never_ends_is_cut_and_its_connection_is_closed(
    content_type, line, monkeypatch
):
    monkeypatch.setenv("KILO_API_KEY", "test")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    server = Endless(content_type, line)
    endless = tier("endless")
    object.__setattr__(endless, "url", f"http://127.0.0.1:{server.port}/")

    results = []
    # In a thread, so that this test FAILS when the call is not cut, and does not hang.
    call = threading.Thread(
        target=lambda: results.append(calls.ask(endless, "100", 0.6, FAST)),
        daemon=True,
    )
    call.start()
    call.join(5)

    assert results and results[0].kind == SLOW
    assert server.closed.wait(5), "the call lives on after it was stopped"
