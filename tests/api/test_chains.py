from types import SimpleNamespace

import pytest

from labpilot.api import asking
from labpilot.api.answering import Shown
from labpilot.api.chains import compare_readers, for_task, two_readers, two_voices
from labpilot.api.saved import SavedResults
from labpilot.llm import CHAIN, LLMClient, LLMError, routes
from labpilot.llm.routes import ROUTES
from labpilot.prompts import (
    BUG_READINGS,
    GATE_MAX_TOKENS,
    SUMMARY_FINAL_TOKENS,
    SUMMARY_MAX_TOKENS,
)


def names(chain):
    return [provider.name for provider in chain]


def test_a_client_gets_a_copy_that_walks_the_route_of_the_task():
    client = LLMClient(chain=CHAIN, total_budget=5.0)

    led = for_task(client, "claims")

    assert names(led.chain) == names(routes.resolve("claims", CHAIN))
    assert led.call_stop == routes.ROUTES["claims"].stop
    assert led.hedge_after == routes.ROUTES["claims"].hedge
    assert led.total_budget == routes.ROUTES["claims"].budget
    assert client.chain == CHAIN  # the caller's client is not changed


def test_every_task_has_a_route_that_resolves_to_live_tiers():
    for task in routes.ROUTES:
        assert for_task(LLMClient(chain=CHAIN), task).chain, task


def test_a_stand_in_without_a_chain_is_used_as_it_is():
    assert for_task("a stand-in", "claims") == "a stand-in"


def test_a_client_with_its_own_short_chain_keeps_it_and_takes_the_stop():
    # A test with three fake tiers: none is named in a route, so the walk is the
    # client's own, and only the hang stop of the task is added.
    fake = SimpleNamespace(name="fake", model="m")
    client = LLMClient(chain=(fake,))

    led = for_task(client, "compare")

    assert led.chain == (fake,)
    assert led.call_stop == routes.ROUTES["compare"].stop


# ---- the summary and the gate: small jobs that must fit a room --------------


def test_every_summary_tier_takes_the_biggest_final_summary_prompt():
    # D144: the final call reads up to SUMMARY_FINAL_TOKENS of sections, so
    # Gemma (16,000 tokens a minute) is no longer on this route.
    chain = for_task(LLMClient(chain=CHAIN), "summary").chain

    assert not [p for p in chain if p.name.startswith("Gemma")]
    for provider in chain:
        provider._check_fits("x" * (3 * SUMMARY_FINAL_TOKENS), SUMMARY_MAX_TOKENS)


def test_the_groq_qwen_only_takes_a_job_with_a_very_short_answer():
    """Groq gives it 1,000 output tokens a minute since December 2026 (a 429 "OTPM"
    said so), so a gate or a summary must not even be sent there."""
    assert "Qwen3.8 27B (Groq)" not in ROUTES["gate"].tiers
    groq = next(p for p in CHAIN if p.name == "Qwen3.8 27B (Groq)")

    for max_tokens in (SUMMARY_MAX_TOKENS, GATE_MAX_TOKENS):
        with pytest.raises(LLMError):
            groq._check_fits("x" * 3_000, max_tokens)
    groq._check_fits("x" * 3_000, 1_000)


def test_no_model_stands_in_both_judges_also_not_as_a_helper():
    """Two votes of one model were equal in 17 of 17 cases, also when both were wrong.
    The first judge could not be read once, the lead of the other one took its place,
    and one model alone "proved" a bug (2026-12-27)."""
    whole = for_task(LLMClient(chain=CHAIN), "judge")
    one, two = two_voices(whole)

    def models(voice):
        return {routes.family_of(tier) for tier in (*voice.chain, *voice.rescue)}

    assert models(one).isdisjoint(models(two))
    assert sorted(names((*one.chain, *two.chain))) == sorted(names(whole.chain))
    # Each judge has somebody behind its first model, on a day when that one is silent.
    assert all(len({t.api_key_env for t in v.chain}) > 1 for v in (one, two))
    assert one.chain[0] == whole.chain[0]


def test_a_client_with_one_model_votes_twice_with_it():
    fake = SimpleNamespace(name="fake", model="m")
    one, two = two_voices(LLMClient(chain=(fake,)))
    assert names(one.chain) == names(two.chain) == ["fake"]
    assert two_voices("a stand-in") == ("a stand-in", "a stand-in")


def test_a_task_brings_its_share_of_the_clock_to_the_client():
    """Without it a slow check eats the time of the answer (clock.py)."""
    check, answer = (for_task(LLMClient(), name) for name in ("compare", "respond_two"))
    assert check.leaves == routes.ROUTES["compare"].leaves > 0
    assert answer.at_least == routes.ROUTES["respond_two"].at_least > 0


def test_both_readers_of_a_bug_check_begin_with_the_model_that_finds_most():
    """A quick model beside it found nothing that the first one did not (M139)."""
    client = for_task(LLMClient(), "bug_check")
    for reader in two_readers(client):
        assert reader.chain[0] == client.chain[0]
        # 19 of 20 readings took at most 23 seconds. Then the quick model starts beside
        # a late one, and it needs 23 to 33 (M139). A check once waited 68 seconds.
        assert reader.total_budget - reader.rescue_seconds >= 23
        assert reader.rescue_seconds > 33 and reader.total_budget <= 60
        # It waits for an account that rests 8 to 10 seconds after a call.
        assert reader.turn_wait > 10
        assert reader.rescue


def test_the_quick_model_reads_at_once_when_the_first_model_cannot():
    """The account of the first model gives about 200 calls an hour, and its model came
    on a free list. Without it both readers walked past the same strong models for 60
    seconds, and nobody read anything (2026-12-27)."""
    client = for_task(LLMClient(), "bug_check")
    strong, safe = two_readers(client)
    models = list(dict.fromkeys(routes.family_of(tier) for tier in safe.chain))
    assert models[0] == routes.family_of(client.chain[0])
    assert models[1] == routes.family_of(client.rescue[0])
    assert sorted(names(strong.chain)) == sorted(names(client.chain))
    assert set(names(client.chain)) <= set(names(safe.chain))


def test_a_stand_in_reads_twice():
    fake = LLMClient(chain=(SimpleNamespace(name="fake", model="m"),))
    assert [names(reader.chain) for reader in two_readers(fake)] == [["fake"]] * 2
    assert two_readers("a stand-in") == ("a stand-in", "a stand-in")


def test_the_strong_reader_of_a_comparison_never_becomes_the_quick_one():
    """Else the quick model starts beside a late strong one and always wins."""
    quick, strong = compare_readers(for_task(LLMClient(), "compare"))
    fast = {routes.family_of(tier) for tier in quick.rescue or quick.chain[:1]}
    assert fast.isdisjoint({routes.family_of(tier) for tier in strong.chain})
    # The slowest of 16 readings took 44 seconds, and more time gave no fact (M137).
    assert strong.rescue == () and 44 < strong.total_budget <= 45
    # It waits for the account that rests 8 to 10 seconds after a call.
    assert strong.turn_wait > 10 > quick.turn_wait


def test_a_late_strong_reader_gets_help_from_another_account():
    """One silent account held a comparison for up to 40 seconds (M137)."""
    _, strong = compare_readers(for_task(LLMClient(), "compare"))
    first = strong.chain[0]
    # The slowest of 16 readings took 21 seconds, so help is rare.
    assert 15 <= strong.hedge_after < strong.total_budget / 2
    assert routes.family_of(first) == "solar-mini-4.5"
    helper = next(t for t in strong.chain if t.api_key_env != first.api_key_env)
    assert routes.family_of(helper) == "MiniMax M3.1 Flash"


def test_the_quick_reader_has_the_others_behind_it_for_a_day_without_quota():
    whole = for_task(LLMClient(), "compare")
    quick, strong = compare_readers(whole)
    assert set(names(quick.chain)) == set(names(whole.chain))
    assert names(quick.chain)[-len(strong.chain) :] == names(strong.chain)


def test_without_a_quick_model_a_comparison_has_one_reader():
    fake = LLMClient(chain=(SimpleNamespace(name="fake", model="m"),))
    assert compare_readers(fake) == (fake, None)
    assert compare_readers("a stand-in") == ("a stand-in", None)


def test_the_app_gives_a_comparison_its_strong_reader():
    client = LLMClient()
    parts = asking._parts(object(), client, saved=SavedResults(object()), shown=Shown())
    compare = parts.tools["compare"]._tool
    assert names(compare._strong.chain) == names(
        compare_readers(for_task(client, "compare"))[1].chain
    )


def test_the_app_gives_the_bug_check_two_readers_and_two_judges():
    client = LLMClient()
    parts = asking._parts(object(), client, saved=SavedResults(object()), shown=Shown())
    check = parts.tools["bug_check"]._tool
    assert len(check._readers) == len(BUG_READINGS) == 2
    assert len({routes.family_of(judge.chain[0]) for judge in check._judges}) == 2


def test_a_report_brings_its_patience_to_the_client():
    report, check = (for_task(LLMClient(), n) for n in ("respond_two", "compare"))
    assert report.turn_wait == ROUTES["respond_two"].turn_wait > check.turn_wait
