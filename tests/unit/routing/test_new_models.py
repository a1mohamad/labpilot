"""New models: 5 real calls, 4 good ones, and nothing that a person refused."""

from __future__ import annotations

import dataclasses

import pytest

from labpilot.llm.registry import CHAIN, GOOGLE_KEYS
from labpilot.llm.registry.added import SHOWN
from scripts.routing import new_models as N
from scripts.routing.calls import (
    EMPTY,
    FULL,
    OK,
    QUICK,
    QUOTA,
    REFUSED,
    UNKNOWN,
    Limits,
    Run,
)
from scripts.routing.decisions import short
from scripts.routing.free_lists import Facts, facts_of
from scripts.routing.speed_check import is_scarce
from scripts.routing.strength import Strength
from scripts.routing.write_ratings import per_day
from tests.unit.routing.fakes import empty, report, result

DAY = "2026-12-26"
FACTS = Facts(200_000, 50_000)


def strengths(**known):
    def rule(model_id, *, effort="high"):
        value = known.get(model_id.split(":")[0].replace("-", "_"), 4)
        return Strength(value, "low", "test", model_id)

    return rule


def offer(provider, *ids, facts=FACTS, **more):
    return report(provider, ids, new=ids, facts=dict.fromkeys(ids, facts), **more)


def find(*reports, refused=(), rule=None, data=None):
    chain = CHAIN
    return N.find(
        reports, chain, set(refused), rule or strengths(), data or empty(), DAY
    )


def calls(name, good, bad=0, kind=EMPTY):
    kinds = [OK] * good + [kind] * bad
    return [result(name, k, s) for k, s in zip(kinds, FULL, strict=False)]


def decide(found, good=5, bad=0, kind=EMPTY, data=None):
    results = {
        c.tier.name: calls(c.tier.name, good, bad, kind) for c in found.candidates
    }
    return N.decide(found, results, data or empty(), DAY, short)


# -------------------------------------------------------------- what is called


@pytest.mark.parametrize("provider", list(SHOWN))
def test_a_new_model_gets_five_calls_at_every_provider(provider):
    """Also where the list states no price: only a real call says if it is free."""
    found = find(offer(provider, "zeta-9", priced=False))
    (job,) = N.jobs(found)
    assert job.sizes == FULL
    assert job.tier.api_key_env == f"{provider}_API_KEY"


def test_bazaarlink_gets_one_call_and_is_only_shown():
    found = find(offer("BAZAARLINK", "zeta-9:free"))
    (job,) = N.jobs(found)
    assert job.sizes == QUICK
    news = decide(found, good=1)
    assert not news.added and "BAZAARLINK" in news.shown and news.first_time
    again = find(offer("BAZAARLINK", "zeta-9:free"), data=news.data)
    assert not again.candidates


def test_an_unknown_gemini_counts_as_twenty_calls_a_day_on_every_key():
    found = find(offer("GOOGLE", "gemini-9-flash-lite"))
    (job,) = N.jobs(found)
    asked = {job.on(call).api_key_env for call in range(len(FULL))}
    assert len(asked) == 5 and asked <= set(GOOGLE_KEYS) and job.patient
    assert is_scarce(job.tier) and per_day("google", job.tier) == 20


def test_the_strongest_model_is_asked_first():
    rule = strengths(a=3, b=5, c=4)
    names = [
        j.tier.model for j in N.jobs(find(offer("KILO", "a", "b", "c"), rule=rule))
    ]
    assert names == ["b", "c", "a"]


def test_a_weak_model_is_named_and_not_called():
    found = find(offer("KILO", "a", "b"), rule=strengths(a=2, b=3))
    assert found.weak == ["a (Kilo)"]
    assert [c.model.model for c in found.candidates] == ["b"]


def test_one_offer_with_two_ids_is_tested_once():
    found = find(offer("KILO", "x/zeta-9", "x/zeta-9:free"))
    assert [c.model.model for c in found.candidates] == ["x/zeta-9:free"]
    # LiteRouter's "-cheap" id has a quota of its own
    found = find(offer("LITEROUTER", "zeta-9:free", "zeta-9-cheap:free"))
    assert len(found.candidates) == 2


def test_an_alias_is_the_same_model():
    r = report(
        "MISTRAL",
        ("zeta-9", "zeta-latest-x"),
        new=("zeta-9", "zeta-latest-x"),
        facts={
            "zeta-9": Facts(1000, None, ("zeta-latest-x",)),
            "zeta-latest-x": Facts(1000, None, ("zeta-9",)),
        },
    )
    assert len(find(r).candidates) == 1


@pytest.mark.parametrize("bad", ['x"y', "a b", "a\nb", "<img>", "x" * 200, "`x`"])
def test_a_strange_id_is_never_used(bad):
    found = find(offer("KILO", bad))
    assert not found.candidates and found.strange


# ------------------------------------------------------------------ the limits


@pytest.mark.parametrize(
    "item",
    [
        {"context_window": 1000, "max_output_tokens": 100},  # LiteRouter, Requesty
        {
            "context_length": 1000,
            "top_provider": {"context_length": 1200, "max_completion_tokens": 100},
        },  # OpenRouter, Kilo
        {"inputTokenLimit": 1000, "outputTokenLimit": 100},  # Google
        {"max_context_length": 1000, "max_completion_tokens": "100"},
        {
            "properties": [
                {"property_id": "context_window", "value": "1000"},
                {"property_id": "max_output_tokens", "value": "100"},
            ]
        },  # Cloudflare
    ],
)
def test_the_limits_are_read_in_the_words_of_every_provider(item):
    found = facts_of(item)
    assert (found.context, found.output) == (1000, 100)


def test_a_missing_limit_is_a_small_safe_number_and_says_so():
    assert N.limits("LITEROUTER", facts_of({"context_window": None})) == (
        N.SAFE_CONTEXT,
        N.SAFE_OUTPUT,
        "safe guess",
    )
    assert N.limits("LITEROUTER", Facts(500_000, None))[2] == "safe guess"
    assert N.limits("LITEROUTER", Facts(500_000, 60_000))[2] == "stated"
    assert N.limits("LITEROUTER", Facts(4_000, None)) == (4_000, 4_000, "safe guess")


def list_of(**facts) -> dict[str, Facts]:
    return {k.replace("_", "-").replace("v41", "v4.1"): f for k, f in facts.items()}


FLASH = list_of(
    deepseek_flash=Facts(),
    deepseek_v41_flash=Facts(1_000_000, 90_000),
    deepseek_v41_flash_1214=Facts(900_000, 100_000),
    glm_5=Facts(5_000, 500),
)


def test_a_size_that_is_not_stated_comes_from_the_same_model():
    """The smallest of each, and never from another model."""
    (c,) = N.find(
        [report("LITEROUTER", FLASH, new=["deepseek-flash"], facts=FLASH)],
        CHAIN,
        set(),
        strengths(),
        empty(),
        DAY,
    ).candidates
    line = c.model
    assert (line.context_window, line.max_output_tokens) == (900_000, 90_000)
    assert line.limits == N.SAME_MODEL


def test_a_stated_size_is_never_replaced_by_the_one_of_a_relative():
    own = N.limits("LITEROUTER", Facts(4_000, None), Facts(900_000, 90_000))
    assert own == (4_000, 4_000, N.SAME_MODEL)
    own = N.limits("LITEROUTER", Facts(4_000, 300), Facts(900_000, 90_000))
    assert own == (4_000, 300, N.STATED)


def test_half_a_size_of_a_relative_is_still_a_guess():
    assert N.limits("LITEROUTER", Facts(), Facts(900_000, None)) == (
        N.SAFE_CONTEXT,
        N.SAFE_OUTPUT,
        N.SAFE_GUESS,
    )


def test_a_model_that_no_rule_knows_has_no_relatives():
    unknown = {"zeta-9": Facts(), "zeta-9-cheap": Facts(900_000, 90_000)}
    assert N.same_model("zeta-9", unknown) == Facts()


def test_our_own_account_limit_is_stronger_than_the_list():
    assert N.limits("GROQ", Facts(131_072, 65_536))[:2] == (8_000, 2_000)


def test_the_line_says_what_the_tier_really_does():
    (c,) = find(offer("TOKEN_HARBOR", "zeta-9:free")).candidates
    assert c.model.max_output_tokens == c.tier.max_output_tokens == 16_384


# ------------------------------------------------------------- what follows


def test_four_good_calls_of_five_add_it_and_it_is_trusted_at_once():
    news = decide(find(offer("KILO", "zeta-9:free")), 4, 1)
    (row,) = news.added
    assert (row.model.model, row.good, row.calls) == ("zeta-9:free", 4, 5)
    assert row.model.name in news.data["sittings"]
    assert news.data["offered"] == {"KILO zeta-9:free": 4}


@pytest.mark.parametrize(
    "good, bad, kind",
    [(3, 2, EMPTY), (3, 0, OK), (3, 1, QUOTA), (0, 1, REFUSED), (1, 1, EMPTY)],
)
def test_less_than_four_good_calls_add_nothing(good, bad, kind):
    news = decide(find(offer("KILO", "zeta-9:free")), good, bad, kind)
    assert not news.added and not news.data["offered"]
    assert "zeta-9:free" in news.failed["KILO"][0]


def test_a_model_that_failed_is_tested_again_but_opens_no_second_pull_request():
    r = offer("KILO", "zeta-9:free")
    first = decide(find(r), 0, 2)
    assert first.first_time
    second = find(r, data=first.data)
    assert len(N.jobs(second)) == 1
    assert not decide(second, 0, 2, data=first.data).first_time


@pytest.mark.parametrize("kind", [QUOTA, UNKNOWN])
def test_a_test_that_says_nothing_is_not_worth_a_pull_request(kind):
    news = decide(find(offer("KILO", "zeta-9:free")), 0, 1, kind)
    assert not news.first_time and news.failed


def test_a_refused_model_is_not_called_and_never_added():
    found = find(offer("KILO", "zeta-9:free"), refused=["KILO zeta-9:free"])
    assert not found.candidates and found.refused
    # another provider is another line
    found = find(offer("ROUTEWAY", "zeta-9:free"), refused=["KILO zeta-9:free"])
    assert found.candidates


def test_only_the_ten_strongest_are_added_in_one_week():
    ids = [f"m-{i}" for i in range(14)]
    rule = strengths(**{f"m_{i}": 5 if i >= 11 else 3 for i in range(14)})
    news = decide(find(offer("KILO", *ids), rule=rule))
    added = [a.model.model for a in news.added]
    assert len(added) == N.MOST_A_WEEK == 10
    assert set(added) >= {"m-11", "m-12", "m-13"}
    assert len(news.waiting) == 4
    assert len(news.data["offered"]) == 10


# -------------------------------------------------- a guess that becomes better


def better(line, offered, value, confidence="medium"):
    def rule(model_id, *, effort="high"):
        return Strength(value, confidence, "based on X", "fam")

    return N.better_strengths([line], offered, rule)


def test_a_guessed_strength_is_replaced_when_it_is_measured():
    (c,) = find(offer("KILO", "zeta-9:free")).candidates
    lines, changed = better(c.model, {"KILO zeta-9:free": 4}, 5)
    assert lines[0].strength == 5 and lines[0].confidence == "medium"
    assert [(a.strength, b.strength) for a, b in changed] == [(4, 5)]


def test_another_guess_replaces_nothing():
    (c,) = find(offer("KILO", "zeta-9:free")).candidates
    assert better(c.model, {"KILO zeta-9:free": 4}, 5, "low") == ([c.model], [])


def test_a_strength_that_a_person_wrote_stays():
    (c,) = find(offer("KILO", "zeta-9:free")).candidates
    assert better(c.model, {"KILO zeta-9:free": 3}, 5) == ([c.model], [])


def test_a_second_name_of_a_model_that_we_have_at_google_is_not_added():
    """gemini-4-helium, 2026-12-24: 5 good calls, all "served by gemini-helium"."""

    def news(provider, served):
        found = find(offer(provider, "gemini-zeta"))
        name = found.candidates[0].tier.name
        good = [dataclasses.replace(r, served=served) for r in calls(name, 5)]
        return N.decide(found, {name: good}, empty(), DAY, short)

    twin = news("GOOGLE", "gemini-helium")
    assert (
        not twin.added and "another name of gemini-helium" in twin.failed["GOOGLE"][0]
    )
    assert news("GOOGLE", "gemini-zeta").added
    assert news("GOOGLE", "").added
    assert news("LITEROUTER", "gemini-helium").added


def test_paid_models_do_not_stop_the_test_of_the_free_ones_behind_them():
    """Cloudflare lists strong models that it refuses on the free plan."""
    ids = [f"@cf/z/m-{i}" for i in range(6)]
    rule = strengths(**{i.replace("-", "_"): 5 for i in ids[:4]})
    found = find(offer("CLOUDFLARE", *ids), rule=rule)

    def ask(tier, size, stop, limits):
        paid = tier.model in ids[:4]
        return result(tier.name, REFUSED if paid else OK, size)

    limits = Limits(retry_wait=0)
    run = Run(lambda t, r: None, limits, ask=ask, gap=lambda t: 0.0)
    news = N.decide(found, run.go(N.jobs(found)), empty(), DAY, short)
    assert sorted(a.model.model for a in news.added) == ids[4:]


@pytest.mark.parametrize("bad", ["https://evil.example/x", "x//y", "//evil.example"])
def test_an_id_that_is_a_link_is_never_used(bad):
    found = find(offer("KILO", bad))
    assert not found.candidates and found.strange


def guessed(**changes):
    facts = {"deepseek-flash": Facts()}
    found = N.find(
        [report("LITEROUTER", facts, new=["deepseek-flash"], facts=facts)],
        CHAIN,
        set(),
        strengths(),
        empty(),
        DAY,
    )
    return dataclasses.replace(found.candidates[0].model, **changes)


def test_a_guessed_size_is_replaced_as_soon_as_the_list_states_it():
    old = guessed()
    assert old.limits == N.SAFE_GUESS
    (new,), changed = N.better_limits([old], [report("LITEROUTER", FLASH, facts=FLASH)])
    assert (new.context_window, new.max_output_tokens) == (900_000, 90_000)
    assert changed == [(old, new)]


def test_a_size_that_a_person_wrote_stays():
    old = guessed(max_output_tokens=20_000)
    (new,), _ = N.better_limits([old], [report("LITEROUTER", FLASH, facts=FLASH)])
    assert (new.context_window, new.max_output_tokens) == (900_000, 20_000)


@pytest.mark.parametrize(
    "today",
    [
        report("LITEROUTER", None),  # its list could not be read
        report("LITEROUTER", ["other"], facts=FLASH),  # not listed today
        report("KILO", FLASH, facts=FLASH),  # another provider
    ],
)
def test_without_the_list_of_its_provider_a_guess_stays(today):
    assert N.better_limits([guessed()], [today]) == ([guessed()], [])


def test_no_added_model_keeps_a_guess_that_shuts_it_out_of_the_answer():
    """deepseek-flash had 8,192 tokens of answer, and the answer asks for 12,000."""
    from labpilot.llm.registry.added import ADDED

    lines = [m for m in ADDED if m.model.startswith("deepseek-flash")]
    assert all(m.max_output_tokens > 24_000 for m in lines)
