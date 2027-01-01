from types import SimpleNamespace

import pytest

from labpilot.api import asking
from labpilot.api.answering import Shown, generate
from labpilot.api.chains import (
    LAST_WRITER_SECONDS,
    compare_readers,
    for_task,
    last_writer,
    two_readers,
    two_voices,
)
from labpilot.api.errors import GenerationUnavailable
from labpilot.api.saved import SavedResults
from labpilot.llm import (
    CHAIN,
    AllFreeTiersExhausted,
    Attempt,
    LLMClient,
    LLMError,
    routes,
)
from labpilot.llm.routes import ROUTES
from labpilot.prompts import GATE_MAX_TOKENS, SUMMARY_FINAL_TOKENS, SUMMARY_MAX_TOKENS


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


def test_two_judges_are_two_different_models():
    # Two votes of one model were equal in 17 of 17 cases, also when both were wrong.
    one, two = two_voices(for_task(LLMClient(chain=CHAIN), "judge"))
    assert routes.family_of(one.chain[0]) != routes.family_of(two.chain[0])
    assert sorted(names(one.chain)) == sorted(names(two.chain))
    assert routes.family_of(two.chain[-1]) == routes.family_of(one.chain[0])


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


def test_the_second_voice_is_never_rescued_by_the_model_of_the_first():
    """Two votes of one model are one vote, and only two may prove a bug (D202)."""
    first, second = two_voices(for_task(LLMClient(), "judge"))
    lead = routes.family_of(first.chain[0])
    assert first.rescue
    assert lead not in {routes.family_of(tier) for tier in second.rescue}


def test_the_second_reader_is_a_quick_model_of_another_family():
    strong, quick = two_readers(for_task(LLMClient(), "bug_check"))
    lead = routes.family_of(strong.chain[0])
    assert {routes.family_of(tier) for tier in quick.chain}.isdisjoint({lead})
    measured = routes.rescue("bug_check")
    assert set(names(quick.chain)) <= set(names(measured))
    assert strong.rescue == quick.rescue == ()
    assert strong.total_budget < ROUTES["bug_check"].budget
    # It waits for the account that rests 8 to 10 seconds after a call.
    assert strong.turn_wait > 10 > quick.turn_wait


def test_without_a_quick_model_there_is_one_reader():
    fake = SimpleNamespace(name="fake", model="m")
    assert len(two_readers(LLMClient(chain=(fake,)))) == 1
    assert two_readers("a stand-in") == ("a stand-in",)


def test_the_strong_reader_of_a_comparison_never_becomes_the_quick_one():
    """Else the quick model starts beside a late strong one and always wins."""
    quick, strong = compare_readers(for_task(LLMClient(), "compare"))
    fast = {routes.family_of(tier) for tier in quick.rescue or quick.chain[:1]}
    assert fast.isdisjoint({routes.family_of(tier) for tier in strong.chain})
    # The slowest of 16 readings took 44 seconds (M134).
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


def app_parts(client, mode="quick"):
    """The parts of the graph as `ask` puts them together, with no database."""
    saved = SavedResults(object())
    return asking._parts(object(), client, saved=saved, shown=Shown(), mode=mode)


def test_the_app_gives_a_comparison_its_strong_reader():
    client = LLMClient()
    parts = app_parts(client)
    compare = parts.tools["compare"]._tool
    assert names(compare._strong.chain) == names(
        compare_readers(for_task(client, "compare"))[1].chain
    )


@pytest.mark.parametrize("mode", ["normal", "deep"])
def test_before_a_loop_the_first_look_waits_for_no_strong_model(mode):
    """The strong readers need 70 seconds, and with a loop they read beside its jobs."""
    parts = app_parts(LLMClient(), mode)
    (reader,) = parts.tools["bug_check"]._tool._readers
    assert parts.tools["compare"]._tool._strong is None
    assert routes.family_of(reader.chain[0]) == "Gemini 3.5 Flash-Lite"
    strong = parts.second_look._hunting
    assert routes.family_of(strong.chain[0]) != "Gemini 3.5 Flash-Lite"
    # One quick judge now, and a second reader of another family at the end.
    (judge,) = parts.tools["bug_check"]._tool._judges._judges
    assert routes.family_of(judge.chain[0]) == "Gemini 3.5 Flash-Lite"


def test_the_app_gives_the_bug_check_two_readers_and_two_judges():
    client = LLMClient()
    parts = app_parts(client)
    check = parts.tools["bug_check"]._tool
    leads = [routes.family_of(reader.chain[0]) for reader in check._readers]
    assert len(set(leads)) == 2
    assert (
        len({routes.family_of(judge.chain[0]) for judge in check._judges._judges}) == 2
    )


@pytest.mark.parametrize("mode", ["quick", "normal", "deep"])
def test_the_last_check_leaves_the_strong_account_to_the_answer(mode):
    """A strong model checked before, and after its silence the weaker model wrote 22 of
    25 answers."""
    parts = app_parts(LLMClient(), mode)
    held = [cell.cell_contents for cell in parts.check_findings.__closure__]
    (reader,) = [one for one in held if hasattr(one, "chain")]
    assert routes.family_of(reader.chain[0]) == "Gemini 3.5 Flash-Lite"
    accounts = {tier.api_key_env for tier in reader.chain[:3]}
    writer = for_task(LLMClient(), "respond_two").chain[0]
    assert writer.api_key_env not in accounts


def test_a_report_brings_its_patience_to_the_client():
    report, check = (for_task(LLMClient(), n) for n in ("respond_two", "compare"))
    assert report.turn_wait == ROUTES["respond_two"].turn_wait > check.turn_wait


def test_when_every_writer_failed_the_one_with_the_most_accounts_gets_its_own_time():
    client = for_task(LLMClient(), "respond_two")
    last = last_writer(client)
    assert {routes.family_of(tier) for tier in last.chain} == {"Gemini 3.5 Flash-Lite"}
    assert len({tier.api_key_env for tier in last.chain}) >= 6
    assert last.at_least == last.total_budget == LAST_WRITER_SECONDS
    assert last_writer("a stand-in") is None


class Writer(LLMClient):
    """The strong ones send nothing; the quick one answers when it is asked alone."""

    def generate(self, prompt, *, max_tokens):
        families = {routes.family_of(tier) for tier in self.chain}
        if families != {"Gemini 3.5 Flash-Lite"}:
            raise AllFreeTiersExhausted(())
        return "written at last"


def test_a_question_gets_an_answer_also_when_the_strong_writers_send_nothing():
    client = for_task(Writer(), "respond_two")
    assert generate(client, "p", max_tokens=9) == "written at last"


def test_each_step_of_the_loop_asks_for_its_own_route(monkeypatch):
    """Under a name of its own a step can be measured and get an order of its own."""
    asked = []
    real = asking.for_task
    monkeypatch.setattr(
        asking,
        "for_task",
        lambda client, task: asked.append(task) or real(client, task),
    )
    app_parts(LLMClient(), "deep")
    assert set(routes.LIKE) <= set(asked)


class Silent(LLMClient):
    """Nobody answers, and the error says who was asked."""

    def generate(self, prompt, *, max_tokens):
        raise AllFreeTiersExhausted(
            tuple(Attempt(n, tier.name, "silent") for n, tier in enumerate(self.chain))
        )


def test_when_the_last_writer_fails_too_the_error_names_every_model():
    client = Silent(chain=for_task(LLMClient(), "respond_two").chain)
    with pytest.raises(GenerationUnavailable) as failed:
        generate(client, "the prompt", max_tokens=10)
    assert [one.model for one in failed.value.attempts] == list(names(client.chain))
