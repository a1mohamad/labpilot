import json
import time

import pytest
import requests
import responses

from labpilot.llm import LLMError, LLMResult, OpenAICompatibleProvider

URL = "https://provider.test/v1/chat/completions"


def build_provider(**extra) -> OpenAICompatibleProvider:
    return OpenAICompatibleProvider(
        name="Test Provider",
        tier=1,
        url=URL,
        model="test/model",
        api_key_env="TEST_API_KEY",
        context_window=8_000,
        max_output_tokens=4_000,
        **extra,
    )


@pytest.fixture
def provider(monkeypatch):
    monkeypatch.setenv("TEST_API_KEY", "secret-key")
    return build_provider()


def ok_body(content="hello", finish_reason="stop", model="test/model-v2"):
    return {
        "model": model,
        "choices": [{"message": {"content": content}, "finish_reason": finish_reason}],
    }


@responses.activate
def test_complete_returns_result_on_success(provider):
    responses.post(URL, json=ok_body())

    result = provider.complete("why do these diverge?")

    assert isinstance(result, LLMResult)
    assert result.text == "hello"
    assert result.model == "test/model-v2"
    assert result.tier == 1
    assert result.attempts == ()


@responses.activate
def test_complete_sends_expected_request(provider):
    responses.post(URL, json=ok_body())

    provider.complete("compare these", max_tokens=16)

    request = responses.calls[0].request
    body = json.loads(request.body)
    assert request.headers["Authorization"] == "Bearer secret-key"
    assert body["model"] == "test/model"
    assert body["messages"] == [{"role": "user", "content": "compare these"}]
    assert body["max_tokens"] == 16


@responses.activate
def test_the_finish_reason_reaches_the_result(provider):
    responses.post(URL, json=ok_body(finish_reason="length"))

    assert provider.complete("hi").finish_reason == "length"


@pytest.mark.parametrize("status", [401, 429, 500])
@responses.activate
def test_complete_raises_llm_error_on_bad_status(provider, status):
    responses.post(URL, status=status, json={"error": {"message": "nope"}})

    with pytest.raises(LLMError, match=str(status)):
        provider.complete("hi")


@responses.activate
def test_complete_raises_llm_error_on_network_failure(provider):
    responses.post(URL, body=requests.exceptions.ConnectTimeout("timed out"))

    with pytest.raises(LLMError) as exc_info:
        provider.complete("hi")

    assert isinstance(exc_info.value.__cause__, requests.exceptions.ConnectTimeout)


@responses.activate
def test_complete_raises_llm_error_on_non_json_body(provider):
    responses.post(URL, body="<html>gateway error</html>", content_type="text/html")

    with pytest.raises(LLMError, match="not JSON"):
        provider.complete("hi")


@responses.activate
def test_complete_raises_llm_error_on_unexpected_shape(provider):
    responses.post(URL, json={"model": "test/model"})

    with pytest.raises(LLMError, match="unexpected response shape"):
        provider.complete("hi")


@pytest.mark.parametrize("content", ["", "   ", None])
@responses.activate
def test_complete_raises_llm_error_on_empty_answer(provider, content):
    responses.post(URL, json=ok_body(content=content))

    with pytest.raises(LLMError, match="empty answer"):
        provider.complete("hi")


def test_complete_raises_llm_error_when_key_missing(provider, monkeypatch):
    monkeypatch.delenv("TEST_API_KEY")

    with pytest.raises(LLMError, match="TEST_API_KEY"):
        provider.complete("hi")


def test_complete_rejects_empty_prompt_as_caller_bug(provider):
    with pytest.raises(ValueError):
        provider.complete("   ")


ACCOUNT_URL = "https://provider.test/accounts/{account_id}/v1/chat/completions"


@pytest.fixture
def account_provider(monkeypatch):
    monkeypatch.setenv("TEST_API_KEY", "secret-key")
    monkeypatch.setenv("TEST_ACCOUNT_ID", "acc-123")
    return OpenAICompatibleProvider(
        name="Account Provider",
        tier=1,
        url=ACCOUNT_URL,
        model="test/model",
        api_key_env="TEST_API_KEY",
        account_env="TEST_ACCOUNT_ID",
        context_window=8_000,
        max_output_tokens=4_000,
    )


@responses.activate
def test_complete_posts_to_url_with_account_id_substituted(account_provider):
    resolved = "https://provider.test/accounts/acc-123/v1/chat/completions"
    responses.post(resolved, json=ok_body())

    account_provider.complete("hi")

    assert responses.calls[0].request.url == resolved


def test_complete_raises_llm_error_when_account_id_missing(
    account_provider, monkeypatch
):
    monkeypatch.delenv("TEST_ACCOUNT_ID")

    with pytest.raises(LLMError, match="TEST_ACCOUNT_ID"):
        account_provider.complete("hi")


@responses.activate
def test_complete_refuses_a_prompt_larger_than_the_context_window(provider):
    with pytest.raises(LLMError, match="context window"):
        provider.complete("x" * 100_000, max_tokens=512)

    assert len(responses.calls) == 0


@responses.activate
def test_complete_refuses_max_tokens_above_the_output_limit(provider):
    with pytest.raises(LLMError, match="output limit"):
        provider.complete("hi", max_tokens=9_000)

    assert len(responses.calls) == 0


def test_extra_body_is_merged_into_the_request():
    reasoning = {"reasoning": {"effort": "high"}}

    payload = build_provider(extra_body=reasoning)._payload("hello", 100)

    assert payload["reasoning"] == {"effort": "high"}
    assert payload["model"] == "test/model"


def test_nothing_extra_is_sent_when_extra_body_is_not_set():
    payload = build_provider()._payload("hello", 100)

    assert set(payload) == {"model", "messages", "max_tokens", "temperature"}


@responses.activate
def test_extra_headers_are_sent_with_the_request(monkeypatch):
    monkeypatch.setenv("TEST_API_KEY", "secret-key")
    responses.post(URL, json=ok_body())

    build_provider(extra_headers={"X-Free-Fallback": "false"}).complete("hello")

    sent = responses.calls[0].request.headers
    assert sent["X-Free-Fallback"] == "false"
    assert sent["Authorization"] == "Bearer secret-key"


def test_only_the_credentials_are_sent_when_no_extra_header_is_set(provider):
    assert set(provider._headers()) == {"Authorization", "Content-Type"}


def test_an_extra_header_cannot_replace_the_credentials(monkeypatch):
    monkeypatch.setenv("TEST_API_KEY", "secret-key")
    headers = build_provider(
        extra_headers={"Authorization": "Bearer other", "Content-Type": "text/plain"}
    )._headers()

    assert headers["Authorization"] == "Bearer secret-key"
    assert headers["Content-Type"] == "application/json"


def test_a_reasoning_model_answer_drops_the_thinking_block():
    content = [
        {"type": "thinking", "thinking": [{"type": "text", "text": "let me think"}]},
        {"type": "text", "text": "the answer"},
    ]

    text, _, _ = build_provider()._extract_message(
        {"choices": [{"message": {"content": content}, "finish_reason": "stop"}]}
    )

    assert text == "the answer"


def test_a_reasoning_model_that_only_thinks_counts_as_an_empty_answer():
    content = [
        {"type": "thinking", "thinking": [{"type": "text", "text": "still thinking"}]}
    ]

    with pytest.raises(LLMError, match="empty answer"):
        build_provider()._extract_message(
            {"choices": [{"message": {"content": content}, "finish_reason": "length"}]}
        )


# --- an error the provider put INSIDE an HTTP 200 -----------------------------

HIDDEN_503 = {
    "id": "gen-1",
    "error": {
        "message": "Upstream error from Nvidia: Service temporarily overloaded",
        "code": 503,
        "metadata": {"error_type": "provider_overloaded"},
    },
}


@responses.activate
def test_an_error_inside_a_200_keeps_the_providers_words_and_its_status(provider):
    """Measured 2026-09-30 on Nemotron 3 through Kilo. It used to be reported as
    'unexpected response shape' with the message cut off."""
    responses.post(URL, json=HIDDEN_503)

    with pytest.raises(LLMError) as raised:
        provider.complete("hi")

    assert raised.value.status == 503
    assert "Service temporarily overloaded" in str(raised.value)
    assert "unexpected response shape" not in str(raised.value)


@responses.activate
def test_a_502_hidden_in_a_200_is_retried_on_the_same_tier_by_the_chain(
    provider, no_sleep
):
    """The reason the status matters: the chain decides by the status, and only
    an LLMError that carries it can be retried."""
    from labpilot.llm import LLMClient

    responses.post(URL, json={"error": {"message": "bad gateway", "code": 502}})
    responses.post(URL, json=ok_body("recovered"))

    result = LLMClient(chain=(provider,)).generate("hi")

    assert result.text == "recovered"
    assert len(responses.calls) == 2


@responses.activate
def test_a_503_hidden_in_a_200_is_asked_once_more_and_then_left(provider, no_sleep):
    from labpilot.llm import AllFreeTiersExhausted, LLMClient

    responses.post(URL, json=HIDDEN_503)

    with pytest.raises(AllFreeTiersExhausted):
        LLMClient(chain=(provider,)).generate("hi")
    assert len(responses.calls) == 2


@responses.activate
def test_a_429_hidden_in_a_200_with_a_daily_reset_retires_the_pool(provider):
    """Its metadata carries the same headers a real 429 would, so the daily-cap
    rule works on it too."""
    from labpilot.llm._failures import pool_is_exhausted

    tomorrow_ms = (time.time() + 86_400) * 1000
    responses.post(
        URL,
        json={
            "error": {
                "message": "Rate limit exceeded: daily limit reached",
                "code": 429,
                "metadata": {
                    "headers": {
                        "X-RateLimit-Limit": "1000",
                        "X-RateLimit-Remaining": "0",
                        "X-RateLimit-Reset": str(int(tomorrow_ms)),
                    }
                },
            }
        },
    )

    with pytest.raises(LLMError) as raised:
        provider.complete("hi")

    assert raised.value.status == 429
    assert raised.value.reset_at - time.time() > 86_000
    assert pool_is_exhausted(raised.value)


@pytest.mark.parametrize("code", [None, "not a number", True, 200, 301, 700, []])
@responses.activate
def test_a_code_that_is_not_an_http_error_leaves_the_status_empty(provider, code):
    responses.post(URL, json={"error": {"message": "odd failure", "code": code}})

    with pytest.raises(LLMError) as raised:
        provider.complete("hi")

    assert raised.value.status is None
    assert "odd failure" in str(raised.value)


@responses.activate
def test_a_numeric_code_sent_as_text_still_counts(provider):
    responses.post(URL, json={"error": {"message": "busy", "code": "503"}})

    with pytest.raises(LLMError) as raised:
        provider.complete("hi")

    assert raised.value.status == 503


@responses.activate
def test_an_error_that_is_just_a_string_is_shown(provider):
    responses.post(URL, json={"error": "the upstream fell over"})

    with pytest.raises(LLMError, match="the upstream fell over"):
        provider.complete("hi")


@responses.activate
def test_an_error_beside_a_real_answer_does_not_throw_the_answer_away(provider):
    """Only a reply with NO choices is a failure. Some gateways attach a warning
    to a good reply, and refusing it would discard paid-for text."""
    body = ok_body("the real answer")
    body["error"] = {"message": "a warning", "code": 503}
    responses.post(URL, json=body)

    assert provider.complete("hi").text == "the real answer"


@pytest.mark.parametrize("empty", [None, {}, "", 0])
@responses.activate
def test_an_empty_error_field_changes_nothing(provider, empty):
    responses.post(URL, json={"model": "test/model", "error": empty})

    with pytest.raises(LLMError, match="unexpected response shape"):
        provider.complete("hi")


@responses.activate
def test_a_daily_429_hidden_in_a_200_says_so_in_its_body_and_rests_long(provider):
    responses.post(
        URL, json={"error": {"message": "daily limit of 60 units", "code": 429}}
    )

    with pytest.raises(LLMError) as raised:
        provider.complete("hi")

    assert raised.value.retry_after == 3600.0


@responses.activate
def test_a_real_call_waits_for_its_turn_at_the_door(provider, monkeypatch):
    turns = []
    monkeypatch.setattr("labpilot.llm.base.wait_for_turn", lambda: turns.append(1))
    responses.post(URL, json=ok_body())
    provider.complete("hi")
    assert turns == [1]


@responses.activate
@pytest.mark.parametrize(
    ("problem", "careful"),
    [(requests.exceptions.SSLError("x"), 1), (requests.exceptions.ReadTimeout("x"), 0)],
)
def test_only_a_broken_connection_makes_the_next_calls_careful(
    provider, monkeypatch, problem, careful
):
    broke = []
    monkeypatch.setattr("labpilot.llm.base.connection_broke", lambda: broke.append(1))
    responses.post(URL, body=problem)
    with pytest.raises(LLMError):
        provider.complete("hi")
    assert len(broke) == careful
