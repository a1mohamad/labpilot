from pathlib import Path

import pytest

from labpilot.llm import (
    CHAIN,
    KNOWN_DEAD,
    ClineProvider,
    GeminiProvider,
    LLMError,
    OpenAICompatibleProvider,
    routes,
)
from labpilot.llm.registry import GOOGLE_KEYS, NOT_TRUSTED
from labpilot.prompts import PROMPT_BUDGET

# What the two-file answer asks for, the biggest of all the tasks.
ANSWER_MAX_TOKENS = routes.TASKS["respond_two"].max_tokens

ROOT = Path(__file__).resolve().parents[3]
ENV_EXAMPLE = ROOT / ".env.example"
SMOKE_WORKFLOW = ROOT / ".github" / "workflows" / "smoke.yaml"
KNOWN_THINKING = ("LOW", "MEDIUM", "HIGH")
# Routeway's free models do not list `reasoning_effort` in their
# supported_parameters (only Muse Glimmer does), so sending one is a guess. They
# are named one by one, never by gateway, so a NEW Routeway tier still has to
# answer the question instead of inheriting the excuse.
ROUTEWAY_WITHOUT_REASONING = (
    "DeepSeek V4 Flash (Routeway)",
    "Gemma 4 26B A4B Darksoul (Routeway)",
    "Gemma 4 26B A4B Moonlight (Routeway)",
    "Gemma 4 26B A4B Musica (Routeway)",
    "Gemma 4 26B A4B Luminous (Routeway)",
    "Gemma 4 26B A4B Chimerax (Routeway)",
    "Gemma 4 26B A4B MeroMero (Routeway)",
    # Added 2026-11-02 on the same rule: an unlisted field is a guess.
    "MiniMax M3.1 Flash (Routeway)",
    "Muse Glimmer 30B (Routeway)",
)
# Bazaarlink's two free models were probed 2026-10-18 without any reasoning
# field: Qwen 3.7 Flash spent no reasoning tokens by default, DeepSeek 0731 about
# 430. Whether a reasoning field is accepted was NOT tested, and an unlisted
# field is a guess, so these are named one by one like Routeway's.
BAZAARLINK_WITHOUT_REASONING = (
    "Qwen 3.7 Flash (Bazaarlink)",
    "DeepSeek V4 Flash 0731 (Bazaarlink)",
)
# Token Harbor's four free models (2026-11-16) were probed without any reasoning
# field; whether one is accepted was NOT tested, and an unlisted field is a guess.
TOKEN_HARBOR_WITHOUT_REASONING = (
    "DeepSeek V4.1 Flash (Token Harbor)",
    "DeepSeek V4 Flash (Token Harbor)",
    "MiMo V2.6 Flash (Token Harbor)",
    "MiMo V2.5 (Token Harbor)",
)
# The three small Mistral models added 2026-10-23 are not reasoning models (the
# catalogue says reasoning: false), so a reasoning field would be a guess. Named
# one by one, like the two groups above.
MISTRAL_SMALL_WITHOUT_REASONING = (
    "Ministral 8B",
    "Mistral Nemo",
    "Ministral 14B",
    # Codestral joined 2026-11-02: a code model, not a reasoning model.
    "Codestral",
)
REJECTS_REASONING = (
    "Devstral 2",
    *ROUTEWAY_WITHOUT_REASONING,
    *BAZAARLINK_WITHOUT_REASONING,
    *TOKEN_HARBOR_WITHOUT_REASONING,
    *MISTRAL_SMALL_WITHOUT_REASONING,
)

# The Gemini-shape twin of REJECTS_REASONING, and it cost a dead tier to find.
# Gemma answers HTTP 400 - "Thinking level is not supported for this model" - to
# MEDIUM, which every Gemini tier ships with, so tier 8 was broken on every call
# since slice 4 added `thinking` (measured 2026-09-11). It is 14,400 requests a
# DAY, the largest generator budget here.
#
# CORRECTED 2026-09-30: that note used to say Gemma refuses EVERY level, and it
# does not. It accepts MINIMAL and HIGH and refuses LOW, MEDIUM and
# thinkingBudget 0. MINIMAL writes no hidden tokens, which is why the 26B is in
# the chain at all.
GEMMA_MODELS = ("gemma-4-31b-it", "gemma-4-26b-a4b-it")
GEMMA_LEVELS = ("MINIMAL", "HIGH")

# Deliberate, measured exceptions. A new name appearing here is a real problem.
# Groq's 8,000 is a TOTAL per-minute budget (prompt + reserved output), so it is
# modelled as a small context_window. Gemma's 16,000 counts input only.
# Qwen3.8 27B (Groq) joined 2026-09-19. Same cause as its Groq sibling: the
# 8,000 is a per-MINUTE budget over prompt AND reserved output, so it can
# never serve a report however large Groq says its context is (131,042).
# It earns its place anyway - _check_fits refuses it locally for nothing,
# and Step 2's small code jobs fit easily at 1,000 requests a day.
OUTPUT_TOO_SMALL = (
    # Hy4 preview on OrcaRouter joined 2026-11-16 with a DELIBERATE 16,384 output
    # cap: the catalogue gives no window or cap, so it serves small jobs only until
    # a long answer is tried.
    "Hy4 preview (OrcaRouter)",
    # Token Harbor joined 2026-11-16 with a DELIBERATE 16,384 output cap: its free
    # allowance (value-based, 7 days, size unknown) and its privacy rule (staff
    # may read free-route conversations) argue for small jobs only.
    "DeepSeek V4.1 Flash (Token Harbor)",
    "DeepSeek V4 Flash (Token Harbor)",
    "MiMo V2.6 Flash (Token Harbor)",
    "Qwen3.8 27B (Groq)",
    # Bazaarlink joined 2026-10-18 with a DELIBERATELY small output cap of 8,192.
    # Its binding limit is a daily quota of 60 "units" for the whole account
    # that grows with the prompt: 13 calls (~70,000 prompt tokens) used it up. A
    # report would spend a large share of the day, so _check_fits turns one away
    # for free and the two tiers serve small jobs only. The number is
    # conservative, not measured - raise it, and take these names out, once the
    # units per token are calibrated.
    "Qwen 3.7 Flash (Bazaarlink)",
    "DeepSeek V4 Flash 0731 (Bazaarlink)",
    # The three small Mistral models joined 2026-10-23 with the same kind of
    # DELIBERATE cap of 8,192 (a local guard, not a measured limit): they must
    # not write a report, and claims are short.
    "Ministral 8B",
    "Mistral Nemo",
    "Ministral 14B",
    "Codestral",
    "MiMo V2.5 (Token Harbor)",
    # GPT-OSS 120B on LiteRouter (2026-11-02): a DELIBERATE 16,384 cap, no long
    # answer was tried on this route.
    "GPT-OSS 120B (LiteRouter)",
    "GPT-OSS 120B (Groq)",
    # The smaller GPT-OSS on the same Groq account (2026-11-02): the same 8,000
    # token per-minute budget, so it can never serve a report either.
    "GPT-OSS 20B (Groq)",
    # the dead tiers, at the tail with the rest of KNOWN_DEAD, in chain order.
    # GLM-5.2 moved from Mistral to OpenRouter's free tier 2026-09-19 and
    # brought a 32,768 context with it, against the 58,000 a report needs. That
    # limit belongs to OpenRouter's free ROUTE, not to the model: LiteRouter's
    # glm-5.2:free took a 37,458-token prompt and a 32,000-token output ask on
    # 2026-10-11, so it left this list and these two dead routes stay on it.
    # Devstral 2 joined them 2026-10-05: the changelog says it moved to paid
    # API access, and its 16,384 output cap is still below a report's 32,000.
    "GLM-5.2 (Kilo)",
    "GLM-5.2",
    "Devstral 2",
    # Beam 1.0 on Cline joined 2026-11-02 with a DELIBERATE 16,384 output cap and
    # went dead 2026-11-15 (402), so it now sits at the very tail.
    "Beam 1.0 (Cline)",
)
# Both Gemma models: the 16,000 is a per-minute INPUT quota, and the 26B joined
# the chain on 2026-09-30 with the same limit. Neither can serve a report.
INPUT_LIMITED = ("gemma-4-26b-a4b-it", "gemma-4-31b-it")

# A tier whose FIELDS say it can write a report and whose WINDOW says it cannot.
# Routeway's deepseek-v4-flash:free holds 42,000 tokens, prompt PLUS output,
# measured 2026-09-29 (a 41,901-token prompt passed, 45,954 was a 400). Its
# max_output_tokens equals that window, so the field test above cannot see it;
# 30,000 of prompt and 32,000 of output is 62,000. Refused locally, for free.
#
# The six Routeway Gemma finetunes hold 62,000 (also measured 2026-09-29). They
# could serve a report while PROMPT_BUDGET was 26,000 (60,600 with the margin)
# and cannot at 30,000 (65,000). That loss is deliberate: they write about 22
# tokens a second and their gateway drops a request after about 121 seconds, so
# they could not finish a report anyway. Checked 2026-10-22: of all 75 tiers,
# these six are the ONLY ones a budget between 26,000 and 33,000 turns away.
CONTEXT_TOO_SMALL = (
    "DeepSeek V4 Flash (Routeway)",
    # Added 2026-11-02: AA v4.3.2 = 43, and its free window is 42,000 as well.
    "MiniMax M3.1 Flash (Routeway)",
    "Gemma 4 26B A4B Darksoul (Routeway)",
    "Gemma 4 26B A4B Moonlight (Routeway)",
    "Gemma 4 26B A4B Musica (Routeway)",
    "Gemma 4 26B A4B Luminous (Routeway)",
    "Gemma 4 26B A4B Chimerax (Routeway)",
    "Gemma 4 26B A4B MeroMero (Routeway)",
)

# Cline lists SIX free models and its API serves only these TWO. Measured
# 2026-09-13: the other four answer
#     403 "<model> is only available via Cline product surfaces"
# on every request - cline-free/muse-spark-1.3-contributor, cline-free/solar-pro4,
# cline-free/longcat-2.0 and deepseek/deepseek-v4-flash. The gate is per MODEL,
# not per namespace, so the id alone cannot tell you which side it is on.
#
# The `:free` suffix on Laguna is load-bearing in the other direction: the
# paid id `poolside/laguna-s-2.1` also answers, and spends credits.
#
# Re-measured 2026-11-02: the free list is now four ids and two of them answer
# (reflection/beam-free in 1.4 s, nvidia/nemotron-3.5-lightning-free in 3.3 s);
# cline-free/nemotron-3.5-super-vl, solar-mini4, solar-pro4 and deepseek-v4.1-
# flash answer 403. Laguna answered HTTP 500 and is KNOWN_DEAD, so it stays
# listed only because the chain still holds that tier. Re-measured 2026-11-03:
# z-ai/glm-5.3-flash moved to Cline Pass and answers 402 (KNOWN_DEAD); it stays
# listed for the same reason.
CLINE_MODELS_THE_API_SERVES = (
    "z-ai/glm-5.3-flash",
    "poolside/laguna-s-2.1:free",
    "reflection/beam-free",
    "nvidia/nemotron-3.5-lightning-free",
)

# Gateways whose free limit is account-wide, so every tier shares ONE pool.
# LiteRouter is NOT here: its dashboard shows a daily limit per model, so its
# tiers own a pool each - see test_every_literouter_tier_owns_a_pool_of_its_own.
GATEWAYS = (
    "KILO_API_KEY",
    "REQUESTY_API_KEY",
    "ORCAROUTER_API_KEY",
    "ROUTEWAY_API_KEY",
    "BAZAARLINK_API_KEY",
    "TOKEN_HARBOR_API_KEY",
)

# What LiteRouter itself says: "7 seconds between messages". 8 is the value that
# was measured to work, and it is a literal so the test cannot follow the
# registry down.
LITEROUTER_REST = 8.0


def test_chain_tiers_are_sequential_from_one():
    assert [provider.tier for provider in CHAIN] == list(range(1, len(CHAIN) + 1))


def test_no_single_pool_can_kill_the_whole_chain():
    pools = {provider.api_key_env for provider in CHAIN}

    for dead in pools:
        survivors = [p.name for p in CHAIN if p.api_key_env != dead]
        assert survivors, dead


def test_no_single_pool_can_stop_a_full_report():
    pools = {provider.api_key_env for provider in CHAIN}

    for dead in pools:
        survivors = [
            p.name
            for p in CHAIN
            if p.api_key_env != dead and p.max_output_tokens >= ANSWER_MAX_TOKENS
        ]
        assert survivors, dead


def test_the_chain_spans_at_least_three_pools():
    pools = {provider.api_key_env for provider in CHAIN}

    assert len(pools) >= 3, pools


def test_every_chain_env_var_is_documented_in_env_example():
    """Matches a DECLARATION line, not the name anywhere in the file.

    The substring version this replaces could not fail: commenting the
    declaration out left the name in the file, so `CLINE_API_KEY` counted as
    documented while nobody could learn they had to set it. Its sibling in
    test_packaging.py was tightened for exactly this on 2026-08-17 and this
    copy kept the loose shape - and that sibling does not cover these names,
    because a provider reads os.environ[self.api_key_env] through a field, so
    an AST scan never sees the literal.
    """
    declared = {
        line.split("=", 1)[0].strip()
        for line in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
        if "=" in line and not line.lstrip().startswith("#")
    }
    required = {provider.api_key_env for provider in CHAIN}
    required |= {
        provider.account_env
        for provider in CHAIN
        if getattr(provider, "account_env", None)
    }

    missing = sorted(required - declared)

    assert not missing, missing


def test_every_chain_env_var_is_mapped_in_the_smoke_workflow():
    workflow = SMOKE_WORKFLOW.read_text(encoding="utf-8")
    required = {provider.api_key_env for provider in CHAIN}
    required |= {
        provider.account_env
        for provider in CHAIN
        if getattr(provider, "account_env", None)
    }

    missing = sorted(
        name
        for name in required
        if f"{name}: ${{{{ secrets.{name} }}}}" not in workflow
    )

    assert not missing, missing


def test_every_google_tier_owns_a_pool_of_its_own():
    """Google bills per PROJECT per MODEL, so each (key, model) is its own
    bucket - and the pool has to say so, or one spent model retires the rest.

    Deliberately NOT a rule about the whole chain: OpenRouter really does have
    one account-wide 50/day, so its three tiers SHARE a pool and that sharing
    is correct. A test demanding globally unique pools would be demanding the
    wrong thing - measured, it fails on 5 tiers that are behaving properly.
    """
    google = [p for p in CHAIN if p.api_key_env.startswith("GOOGLE")]
    pools = [p.pool for p in google]

    assert google, "no Google tiers left to check"
    assert len(set(pools)) == len(pools), pools
    assert all(p.pool == f"{p.api_key_env}:{p.model}" for p in google)


def test_a_model_repeats_only_when_it_is_a_second_account():
    """A repeat that is NOT a second account is a copy-paste mistake."""
    seen: dict[str, set[str]] = {}
    for provider in CHAIN:
        seen.setdefault(provider.model, set()).add(provider.api_key_env)

    wrong = {
        model: keys
        for model, keys in seen.items()
        if len(keys) == 1 and [p.model for p in CHAIN].count(model) > 1
    }

    assert not wrong, f"{wrong} repeat on ONE key, so the second is dead weight"


def test_every_google_model_sits_on_every_account_in_key_order():
    """Three accounts since 2026-10-22. A model that missed a twin would leave a
    whole allowance unused (20 a day for a Flash, 500 for a Flash-Lite, 14,400
    for a Gemma) and nothing would fail: the chain would just answer from a
    weaker model sooner."""
    for index, provider in enumerate(CHAIN):
        if provider.api_key_env != GOOGLE_KEYS[0]:
            continue
        twins = CHAIN[index : index + len(GOOGLE_KEYS)]

        assert [t.api_key_env for t in twins] == list(GOOGLE_KEYS), provider.name
        assert {t.model for t in twins} == {provider.model}, provider.name


def test_every_chain_provider_declares_its_token_limits():
    missing = [
        provider.name
        for provider in CHAIN
        if not provider.context_window or not provider.max_output_tokens
    ]

    assert not missing, missing


def test_no_provider_promises_more_output_than_its_context_window():
    over = [
        provider.name
        for provider in CHAIN
        if provider.max_output_tokens > provider.context_window
    ]

    assert not over, over


def test_only_known_tiers_cannot_serve_a_full_report():
    unable = [
        provider.name
        for provider in CHAIN
        if provider.max_output_tokens < ANSWER_MAX_TOKENS
    ]

    assert unable == list(OUTPUT_TOO_SMALL), unable


def test_only_known_tiers_are_blocked_by_an_input_limit():
    blocked = sorted(
        {provider.model for provider in CHAIN if provider.max_input_tokens is not None}
    )

    assert blocked == sorted(INPUT_LIMITED), blocked


def test_an_input_limited_tier_costs_no_request():
    blocked = [p for p in CHAIN if p.max_input_tokens is not None]
    oversized = "x" * (max(p.max_input_tokens for p in blocked) * 4)

    for provider in blocked:
        with pytest.raises(LLMError, match="input"):
            provider._check_fits(oversized, 1024)


def test_every_tier_we_believe_can_serve_a_report_really_can():
    """OUTPUT_TOO_SMALL names them by FIELD. This checks the RULE.

    test_only_known_tiers_cannot_serve_a_full_report compares
    max_output_tokens against ANSWER_MAX_TOKENS, which is one field and not
    what the chain applies. `_check_fits` enforces the SUM - prompt plus
    reserved output against the context window - so a tier with a generous
    max_output and a small CONTEXT passes that test and still cannot serve a
    report: 30,000 of prompt plus 32,000 of output is 62,000.

    GLM-5.2's move to OpenRouter on 2026-09-19 brought exactly that shape, a
    32,768 context, and it was caught by its output cap rather than by the
    limit that actually binds. The next tier like it might not be so lucky -
    it would sit in the report chain, be tried on every report, and fail at
    the provider instead of here.
    """
    prompt = "x" * (PROMPT_BUDGET * 3)
    excused = (
        set(OUTPUT_TOO_SMALL)
        | set(CONTEXT_TOO_SMALL)
        | {provider.name for provider in CHAIN if provider.model in INPUT_LIMITED}
    )

    for provider in CHAIN:
        if provider.name in excused:
            continue
        provider._check_fits(prompt, ANSWER_MAX_TOKENS)


def test_a_tier_with_too_small_a_window_costs_no_request():
    """The other half of the excuse: it must really be refused, and for free.

    CONTEXT_TOO_SMALL is a promise that _check_fits turns these tiers away
    before any HTTP call. If a window is ever raised past what a report needs,
    the name is stale and the excuse is hiding a tier that could serve one.
    """
    prompt = "x" * (PROMPT_BUDGET * 3)
    by_name = {provider.name: provider for provider in CHAIN}

    for name in CONTEXT_TOO_SMALL:
        with pytest.raises(LLMError, match="context"):
            by_name[name]._check_fits(prompt, ANSWER_MAX_TOKENS)


def test_the_two_qwen_hosts_do_not_share_a_reasoning_value():
    """THE SAME MODEL ON TWO HOSTS TAKES TWO DIFFERENT WORDS, measured.

        Cloudflare  reasoning_effort=high   -> 400 "Supported types are
                                                    xhigh (default), medium,
                                                    and low"
        Groq        reasoning_effort=xhigh  -> 400 "invalid Qwen3.8
                                                    reasoning_effort"
        Groq        reasoning_effort=high   -> 200

    So a tidy-up that gave both the shared OPENAI_REASONING constant would
    make every Cloudflare Qwen call a 400. The chain would swallow it and
    fall through, so nothing would look broken - the tier would simply stop
    existing, at the cost of one request per report.

    This file already records that the same model on two hosts has different
    LIMITS. It also has different PARAMETER VOCABULARY.
    """
    cloudflare = next(p for p in CHAIN if p.name == "Qwen3.8 27B")
    groq = next(p for p in CHAIN if p.name == "Qwen3.8 27B (Groq)")

    # The premise, and the two hosts spell it differently: Cloudflare
    # namespaces its own catalogue with "@cf/".
    assert cloudflare.model.removeprefix("@cf/") == groq.model, (
        "these must be the SAME underlying model, or the finding is about two "
        "different things"
    )
    assert cloudflare.extra_body == {"reasoning_effort": "xhigh"}
    assert groq.extra_body == {"reasoning_effort": "high"}
    assert cloudflare.extra_body != groq.extra_body, (
        "one shared constant would 400 on Cloudflare for every call"
    )


# Gemini 4 Hydrogen sends no thinking level at all: its default is the setting
# Artificial Analysis scored (51), and no level was ever tried on it (31.21).
NO_THINKING_FIELD = ("gemini-4-hydrogen",)


def _thinking_tiers():
    """The Gemini tiers that share one level. Gemma has its own levels."""
    return [
        provider
        for provider in CHAIN
        if isinstance(provider, GeminiProvider)
        and provider.model not in GEMMA_MODELS
        and provider.model not in NO_THINKING_FIELD
    ]


def test_gemini_4_hydrogen_sends_no_thinking_level_on_any_key():
    hydrogen = [p for p in CHAIN if getattr(p, "model", None) == "gemini-4-hydrogen"]
    assert [p.name for p in hydrogen] == ["Gemini 4 Hydrogen"] + [
        f"Gemini 4 Hydrogen (key {n})" for n in range(2, len(GOOGLE_KEYS) + 1)
    ]
    assert all(p.thinking is None for p in hydrogen)


def test_every_gemini_tier_uses_a_thinking_level_google_accepts():
    levels = [provider.thinking for provider in _thinking_tiers()]

    assert levels
    assert all(level in KNOWN_THINKING for level in levels), levels


def test_the_google_tiers_do_not_drift_apart():
    levels = {provider.thinking for provider in _thinking_tiers()}

    assert len(levels) == 1, levels


def test_a_gemma_tier_only_asks_for_a_thinking_level_gemma_accepts():
    """The other half, and the half that was missing.

    Without this, "all Gemini tiers agree" is satisfied again the moment
    somebody puts MEDIUM back on Gemma to tidy up - and the tier dies silently
    on every call, which is exactly what happened for weeks. Gemma accepts
    MINIMAL and HIGH, or no field at all; LOW and MEDIUM answer HTTP 400.
    """
    gemma = [
        provider
        for provider in CHAIN
        if isinstance(provider, GeminiProvider) and provider.model in GEMMA_MODELS
    ]
    assert len(gemma) >= 4, "premise: both Gemma models, both keys"

    wrong = [
        f"{provider.name}: {provider.thinking}"
        for provider in gemma
        if provider.thinking is not None and provider.thinking not in GEMMA_LEVELS
    ]

    assert not wrong, (
        f"{wrong} ask for a level Gemma refuses with HTTP 400, so every call "
        f"fails. Use MINIMAL, HIGH, or None."
    )


def test_the_gemma_26b_is_in_the_chain_with_minimal_thinking_on_both_keys():
    """The decision, pinned so it cannot be undone by a tidy-up: added
    2026-09-30 at the user's instruction because MINIMAL took it from 7.1s to
    2.5s with no hidden tokens, from a 14,400-a-day pool of its own."""
    tiers = [provider for provider in CHAIN if provider.model == "gemma-4-26b-a4b-it"]

    assert [provider.api_key_env for provider in tiers] == list(GOOGLE_KEYS)
    assert {provider.thinking for provider in tiers} == {"MINIMAL"}


def test_the_gemma_26b_sits_above_the_31b():
    """Placed on AA v4.3.2: the 26B A4B 17, the 31B 15. (Muse Glimmer, 18, used
    to be the upper bound; both its routes are NOT_TRUSTED since 2026-11-16.)"""
    names = [provider.name for provider in CHAIN]

    assert (
        names.index("MiniMax M2.7 (LiteRouter)")
        < names.index("Gemma 4 26B A4B")
        < names.index("Gemma 4 26B A4B (key 2)")
        < names.index("Gemma 4 31B")
    )
    assert names.index("Gemma 4 26B A4B (key 2)") == names.index("Gemma 4 26B A4B") + 1


def test_the_reranker_built_from_the_gemma_26b_still_runs_with_no_thinking():
    """The chain default must never reach the reranker. Its 0.732 MRR was
    measured with thinking on, and nobody has measured it with thinking off."""
    from labpilot.api.reranking import RANKING_CONFIG

    assert RANKING_CONFIG["thinking"] is None


def test_a_gateway_route_comes_before_its_openrouter_twin():
    """SAME MODEL -> the bigger free allowance goes first. That is the rule.

        OpenRouter   50 requests per DAY   (our account)
        Kilo        200 requests per HOUR  (per IP)

    One hour of Kilo is four times our whole OpenRouter day, and the two are
    separate accounts - measured, three Kilo calls left our OpenRouter
    counter at 17 of 50. So spending OpenRouter first throws away the scarcer
    pool for nothing.

    Nothing else catches a reordering. Both routes answer, the report still
    comes out, and the only symptom is running out of OpenRouter days earlier
    than necessary - which is invisible until it happens.
    """
    positions = {(p.model, p.api_key_env): p.tier for p in CHAIN}
    twins = [
        (model, key)
        for (model, key) in positions
        if key == "OPENROUTER_API_KEY" and (model, "KILO_API_KEY") in positions
    ]
    assert twins, "no Kilo/OpenRouter twin left - delete this test or the tiers"

    for model, key in twins:
        kilo = positions[(model, "KILO_API_KEY")]
        openrouter = positions[(model, key)]
        assert kilo < openrouter, (
            f"{model}: Kilo is tier {kilo} and OpenRouter is tier "
            f"{openrouter}. The larger free allowance must come first - "
            f"200/hour against 50/day."
        )


def test_each_gateway_shares_one_quota_pool():
    """Kilo's 200/hour is per IP and Requesty's 200/day is per account.

    Neither is per model, so every tier on one gateway must share ONE pool.
    Split them and a single 429 stops skipping its siblings: the chain would
    retry the same exhausted allowance nine times over, spending nine
    requests to learn one fact.

    This is the mirror of test_every_google_tier_owns_a_pool_of_its_own -
    Google bills per model, so there the pools must DIFFER. Same question,
    opposite answer, and getting it backwards is silent either way.
    """
    for env_var in GATEWAYS:
        pools = {p.quota_pool for p in CHAIN if p.api_key_env == env_var}
        tiers = [p.name for p in CHAIN if p.api_key_env == env_var]
        assert len(tiers) > 1, f"{env_var} has too few tiers to test"
        assert pools == {env_var}, (
            f"{env_var} has {len(tiers)} tiers across pools {sorted(pools)}. "
            f"Its limit is not per model, so one spent pool must retire them "
            f"all at once."
        )


# Artificial Analysis Intelligence Index v4.3.2, read from each model's own page
# on 2026-10-11 (V3.2 and GLM-5 are marked estimates there). They are literals so
# the test cannot follow the registry when somebody reorders it. Only the models
# placed by this table are listed: a model with no score is not here, because
# its place rests on something else.
#
# 2026-11-02: the families that LEFT the free list (V4 Pro, GLM-5.2, MiniMax M3,
# GLM-5, Kimi, GLM-5.1) are gone from this table, because their only tiers now
# sit in KNOWN_DEAD at the tail and the test compares the FIRST tier of each
# family. The new families are read from v4.3.2 pages too, and the notes in
# registry.py say where a score rests on a comparison page and not a model page.
#
# 2026-11-08: "DeepSeek V4 Pro cheap" (36, V4 Pro's score) and "GLM-5.2 cheap"
# (34, GLM-5.2's score) are back in the table, because both answered a live call
# again and left KNOWN_DEAD. The "-cheap" serving is not proven identical to its
# base, as for every "-cheap" id here. GLM-5.3 cheap, DeepSeek V4.1 Flash 1017,
# DeepSeek V4 Flash 0731 stable and MiMo V2.6 Flash are NOT listed: the first
# three are builds of families already scored, and MiMo is scored only on the v5
# page (AA_V5_SCORES below), which must not be mixed with this v4.3.2 table.
#
# 2026-11-10: "MiniMax M3.1 Flash" (43) and "Ling 3.1 Flash" (41) left this table.
# Their order comes from the v5 page (AA_V5_SCORES), where Ling is above
# MiniMax, and one model must never be in both tables.
AA_SCORES = {
    "DeepSeek V4.1 Flash": 39,
    "DeepSeek V4 Pro cheap": 36,
    "DeepSeek V4 Flash": 34,
    "Gemini 3.5 Flash-Lite": 23,
    "MiniMax M2.7": 23,
    "DeepSeek V3.2": 16,
}
# 2026-11-15: "GLM-5.2 cheap" (34), "GLM-5.1 cheap" (26) and "Mistral Large 3" (9)
# left this table because LiteRouter dropped them from its free list: a dead
# tier sits at the tail on purpose, so its place says nothing about its score.
# "Hy3" (23) left it on 2026-11-16 for the same reason: its only live route,
# OrcaRouter's, is in NOT_TRUSTED, and LiteRouter's is dead. "Muse Glimmer 30B"
# (18) left it the same day: both its routes (Requesty, Routeway) are NOT_TRUSTED.
# Artificial Analysis reports its index to the nearest point, and this project
# reads a gap of one as a tie. Only a gap of TWO or more has to be in order.
AA_TIE = 1


def test_the_models_we_scored_are_ordered_by_their_artificial_analysis_score():
    """The chain is ordered by measured capability. Every route to a model
    counts - the first one is where the chain first reaches that model - and the
    family is the name before the gateway, so a "-cheap" id (a different family
    name) is not mistaken for its base.

    Nothing else catches a reordering: all of them answer, the report still
    comes out, and the only symptom is a weaker model answering when a stronger
    one was free.
    """
    first_tier = {
        family: min(p.tier for p in CHAIN if p.name.split(" (")[0] == family)
        for family in AA_SCORES
    }

    for stronger, high in AA_SCORES.items():
        for weaker, low in AA_SCORES.items():
            if high - low > AA_TIE:
                assert first_tier[stronger] < first_tier[weaker], (
                    f"{stronger} ({high}) is reached at tier "
                    f"{first_tier[stronger]} and {weaker} ({low}) at tier "
                    f"{first_tier[weaker]}: Artificial Analysis scores "
                    f"{stronger} higher."
                )


# Artificial Analysis Intelligence Index v5.0.1, read on 2026-11-08 from ONE page
# (a screenshot of the live chart, 29 models). It is a second table and not a
# replacement: v5 dropped GDPval, so the same model scores differently (MiniMax
# M3.1 Flash 43 on v4.3.2, 29 here) and the two indexes must never be mixed in one
# comparison. Only the families that appear on that page are listed.
AA_V5_SCORES = {
    "DeepSeek V4.1 Flash 1017": 33,
    "Gemini 3.8 Flash": 31,
    "Ling 3.1 Flash": 30,
    "MiniMax M3.1 Flash": 29,
    # Added 2026-11-16: read from the same chart; its only route is Token Harbor's.
    "MiMo V2.6 Flash": 27,
    "Qwen3.8 27B": 20,
}


def test_the_models_on_the_v5_page_are_ordered_by_their_v5_score():
    """The same rule as the v4.3.2 test, on the one index that scores all of
    these models on a single page. A gap of one is a tie; two or more must be in
    order, counting every route to a model."""
    first_tier = {
        family: min(p.tier for p in CHAIN if p.name.split(" (")[0] == family)
        for family in AA_V5_SCORES
    }

    for stronger, high in AA_V5_SCORES.items():
        for weaker, low in AA_V5_SCORES.items():
            if high - low > AA_TIE:
                assert first_tier[stronger] < first_tier[weaker], (
                    f"{stronger} ({high}) is reached at tier "
                    f"{first_tier[stronger]} and {weaker} ({low}) at tier "
                    f"{first_tier[weaker]}: AA v5.0.1 scores {stronger} higher."
                )


def test_every_literouter_tier_owns_a_pool_of_its_own():
    """The mirror of test_each_gateway_shares_one_quota_pool, and the answer
    differs on purpose: LiteRouter's dashboard shows "Daily limit: Free tier
    (100)" or "(∞)" on each model's own card.

    The costs of being wrong are asymmetric. One shared pool when the limit is
    per model lets a single spent model retire every sibling for the request;
    split pools when the limit is account-wide waste one request. So they are
    split, and this test is what stops a tidy-up putting them back together.
    """
    literouter = [p for p in CHAIN if p.api_key_env == "LITEROUTER_API_KEY"]
    pools = [p.pool for p in literouter]

    assert len(literouter) > 1, "expected more than one LiteRouter tier"
    assert len(set(pools)) == len(pools), pools
    assert all(p.pool == f"LITEROUTER_API_KEY:{p.model}" for p in literouter), pools


def test_every_literouter_tier_rests_between_calls():
    """LiteRouter answers HTTP 403 to a second message inside 7 seconds, on any
    model, so a tier that follows another one on the gateway would be refused
    for nothing. A tier without the rest is a tier that fails whenever its
    neighbour just ran."""
    literouter = [p for p in CHAIN if p.api_key_env == "LITEROUTER_API_KEY"]

    assert literouter, "no LiteRouter tier left - delete this test or the key"
    for provider in literouter:
        assert provider.seconds_between_calls >= LITEROUTER_REST, (
            f"{provider.name} rests {provider.seconds_between_calls}s between "
            f"calls; LiteRouter refuses anything under 7."
        )


def test_routeway_tiers_carry_a_short_read_timeout_of_their_own():
    """Routeway HANGS instead of refusing, measured 2026-09-29.

    Three DeepSeek calls and a 59K Gemma prompt ran past 60 seconds with no
    reply, while real answers took 1-26s. The default read timeout is 600s and
    the whole chain has 900s, so one hang on the default would spend two
    thirds of the budget on a single dead tier and leave the rest almost
    nothing.

    The 180 is a literal on purpose: computing it from the default would make
    the test pass whatever the default became.
    """
    routeway = [p for p in CHAIN if p.api_key_env == "ROUTEWAY_API_KEY"]

    assert routeway, "no Routeway tier left - delete this test or the key"
    for provider in routeway:
        assert provider.timeout[1] <= 180.0, (
            f"{provider.name} waits {provider.timeout[1]:.0f}s for a reply. "
            f"Routeway hangs rather than refusing, so anything past 180s is "
            f"the chain budget spent on one dead tier."
        )


def test_every_bazaarlink_tier_refuses_the_paid_fallback():
    """Past the free quota, an account with a positive balance is billed.

    Bazaarlink's docs: "if you exceed the free quota and your balance is
    positive, the extra requests are billed at the model's listed paid price".
    `X-Free-Fallback: false` turns that into a 429. The balance is $0 today, so
    nothing could be billed - which is exactly why nobody would notice the
    header going missing, and why a tier added later could cost real money the
    day somebody tops the account up.
    """
    bazaarlink = [p for p in CHAIN if p.api_key_env == "BAZAARLINK_API_KEY"]

    assert len(bazaarlink) >= 2, "expected both Bazaarlink tiers"
    for provider in bazaarlink:
        assert provider.extra_headers == {"X-Free-Fallback": "false"}, provider.name


def test_every_cline_tier_is_a_model_the_api_actually_serves():
    """Four of Cline's six free models are API-blocked, and blocked SILENTLY.

    They answer 403 "only available via Cline product surfaces", which the
    chain treats as "next tier" - so the report still arrives and nobody
    notices that a tier is dead weight costing a request on every single call.
    That is exactly how Gemma stayed broken for weeks.

    The gate is per MODEL, not per namespace: deepseek/deepseek-v4-flash is an
    ordinary catalogue id and is still refused, while z-ai/glm-5.3-flash is on
    the same free list and answers. So the id cannot be reasoned about - it has
    to be measured, and the measurement lives in the list above.
    """
    serves = set(CLINE_MODELS_THE_API_SERVES)
    unreachable = [
        provider.name
        for provider in CHAIN
        if isinstance(provider, ClineProvider) and provider.model not in serves
    ]

    assert not unreachable, (
        f"{unreachable} are refused by Cline's API with 403 on every call, so "
        f"they burn a request per report and can never answer. Only "
        f"{sorted(serves)} are served."
    )


def test_the_cline_tiers_do_not_share_a_quota_pool():
    """A decision that otherwise lives only in a comment.

    Whether Cline's free quota is per account or per model is UNKNOWN, and the
    costs of being wrong are asymmetric: sharing a pool when the quota is
    per-model silently loses a whole free tier, while splitting it when the
    quota is per-account wastes one request. So they are split, and that has to
    be defended by something - collapsing them back onto the bare API key would
    otherwise look like tidying up.
    """
    cline = [p for p in CHAIN if isinstance(p, ClineProvider)]
    pools = [p.pool for p in cline]

    assert len(cline) >= 2, "expected more than one Cline tier"
    assert len(set(pools)) == len(pools), pools
    assert all(p.pool == f"{p.api_key_env}:{p.model}" for p in cline), pools


def test_every_tier_that_accepts_reasoning_asks_for_it():
    missing = [
        provider.name
        for provider in CHAIN
        if isinstance(provider, OpenAICompatibleProvider)
        and not provider.extra_body
        and provider.name not in REJECTS_REASONING
    ]

    assert not missing, missing


def test_the_known_dead_tiers_wait_at_the_end_of_the_chain():
    """A dead tier is kept, but never where the chain reaches it first.

    The chain treats a 404 as "next tier", so a dead tier high up does not
    break a report - it silently spends a request on EVERY report, which is
    how both DeepSeek routes sat at positions 6 and 7 for five days. At the
    end it is reached only when every live tier above it has already failed.

    Moving one back up is allowed, and this test forces it to be deliberate:
    take the name out of KNOWN_DEAD, which is a claim that it answers again.
    """
    tail = [provider.name for provider in CHAIN[-len(KNOWN_DEAD) :]]
    # every POSITION, not only the tail: a dead tier listed twice - once near
    # the top, once at the end - passes a tail check and still costs a request
    # on every report. Mutation testing found exactly that hole.
    above = [p.name for p in CHAIN[: -len(KNOWN_DEAD)] if p.name in KNOWN_DEAD]

    assert not above, f"{above} are known dead and sit above the tail"
    assert tail == list(KNOWN_DEAD), (
        f"the chain ends {tail}, but the known-dead tiers are {list(KNOWN_DEAD)}. "
        f"A dead tier anywhere else costs a request on every report."
    )


def test_the_not_trusted_tiers_sit_after_every_trusted_tier_and_before_the_dead():
    """NOT_TRUSTED answers sometimes, so a route may use it only LAST.

    The block must be exactly the names listed, in order, right before the dead
    tiers: a not-trusted tier higher up would be tried first on every report and
    fail most of the time, and a trusted tier below it would never be reached
    before a flaky one.
    """
    names = [p.name for p in CHAIN]
    start = len(CHAIN) - len(KNOWN_DEAD) - len(NOT_TRUSTED)

    assert names[start : start + len(NOT_TRUSTED)] == list(NOT_TRUSTED)
    assert names[len(CHAIN) - len(KNOWN_DEAD) :] == list(KNOWN_DEAD)
    assert not set(NOT_TRUSTED) & set(KNOWN_DEAD), "a tier is dead or not trusted"
    assert len(set(NOT_TRUSTED)) == len(NOT_TRUSTED)
    # And nothing not trusted anywhere above the block.
    assert not [n for n in names[:start] if n in NOT_TRUSTED]


def test_only_the_gemma_31b_on_google_is_not_trusted_on_every_key():
    """Three sittings on 2026-11-16 and 17, and the rule: trusted in 2 of 3.

    The 26B failed 0 of 2, then passed 5 of 5, then passed 4 of 5: trusted. The
    31B passed 2 of 4, then 1 of 3, then 5 of 5 (but 36 to 66 s a call): trusted
    in 1 of 3 only, so its three Google tiers are in NOT_TRUSTED. Requesty's
    Gemma 31B answered 5 of 5, so it is a different, trusted route.
    """
    google_gemma = [
        p.name
        for p in CHAIN
        if getattr(p, "url", "").startswith("https://generativelanguage")
        and "Gemma" in p.name
    ]
    big = [name for name in google_gemma if "31B" in name]
    small = [name for name in google_gemma if "26B" in name]

    assert len(big) == len(GOOGLE_KEYS) and len(small) == len(GOOGLE_KEYS), (
        "premise: two models on every key"
    )
    assert set(big) <= set(NOT_TRUSTED)
    assert not set(small) & set(NOT_TRUSTED)
    assert "Gemma 4 31B (Requesty)" not in NOT_TRUSTED


def test_no_gateway_is_not_trusted_as_a_whole_when_it_has_a_steady_route():
    """The rule is reliability, not quota size (the user's definition).

    Routeway's Gemma finetunes answered 6 of 6 in 1.7 to 2.9 s, so only the
    flaky Routeway model is listed and its Gemma tiers stay trusted.
    """
    trusted_routeway = [
        p.name
        for p in CHAIN
        if "routeway" in getattr(p, "url", "")
        and p.name not in NOT_TRUSTED
        and p.name not in KNOWN_DEAD
    ]

    assert any("Gemma" in name for name in trusted_routeway), trusted_routeway


# Dead tiers with NO live route to the same model, and the reason each is allowed.
# Named one by one, never by provider, so a NEW dead tier still has to have a
# twin or earn a line here. Both are Mistral models the free plan stopped
# serving on 2026-10-05, measured: 429 with a limit of 0 requests a minute.
NO_LIVE_ROUTE = (
    # Its only other route was LiteRouter's mistral-medium-2508:free, which left
    # the free list on 2026-10-11 (403 "not available or misspelled"). Mistral's
    # own route is at limit 0 on this account, so nothing live reaches it.
    "Mistral Medium",
    # Deprecated by Mistral in favour of Mistral Small 4, which the API now
    # serves under this name - and that model is at limit 0 on this account.
    "Magistral Small",
    # The changelog: "Devstral 2.0 moves to paid API access" (2026-01-27).
    "Devstral 2",
    # 2026-11-02: models whose ONLY free routes left their gateways' lists. Each
    # was probed and answered an error on every call (LiteRouter 403 "not
    # available or misspelled", Kilo 404, Cline 500, OpenRouter 404 "unavailable
    # for free"). A twin on another gateway would take the name off this list.
    "DeepSeek V4.1 Flash stable (LiteRouter)",
    "DeepSeek V4 Pro (LiteRouter)",
    # 2026-11-08: "DeepSeek V4 Pro cheap" and "GLM-5.2 cheap" answered again and
    # are live, so they are NOT here. Only the plain ids below are still dead,
    # and a "-cheap" id is its own family, so it is no twin of its base.
    "GLM-5.2 (LiteRouter)",
    "GLM-5.2 (Kilo)",
    "GLM-5.2",
    "MiniMax M3 (LiteRouter)",
    "MiniMax M3 cheap (LiteRouter)",
    "GLM-5 (LiteRouter)",
    "Kimi K2.6 cheap (LiteRouter)",
    # Only a "-cheap" id of GLM-5.1 is still free, and that is its own family.
    "GLM-5.1 (LiteRouter)",
    "Kimi K2.7 Code cheap (LiteRouter)",
    "Laguna S 2.1 (Cline)",
    "Laguna S 2.1 (Kilo)",
    "Inkling Small (Kilo)",
    "Step 3.7 Flash (Kilo)",
    "Nemotron 3 Super (Kilo)",
    "Nemotron 3 Super",
    # 2026-11-15: left LiteRouter's free list, and no other gateway serves them.
    # Each "-cheap" id is its own family, and "Hy3 (LiteRouter)" is NOT here
    # because OrcaRouter still serves Hy3.
    "GLM-5.3 cheap (LiteRouter)",
    "Qwen3.8 Flash (LiteRouter)",
    "Qwen3.8 Flash stable (LiteRouter)",
    # (MiMo V2.6 Flash left this list 2026-11-16: Token Harbor serves it.)
    "GLM-5.2 cheap (LiteRouter)",
    "GLM-5.1 cheap (LiteRouter)",
    "Qwen3 Coder (LiteRouter)",
    "Mistral Large 3 (LiteRouter)",
    # 2026-11-15: Cline moved Beam off its free list (402). "Ling 3.1 Flash (Kilo)"
    # is NOT here because Requesty still serves Ling.
    "Beam 1.0 (Cline)",
    # 2026-11-20: left LiteRouter's free list (403 "not available or misspelled").
    # "DeepSeek V4 Flash 0731 (LiteRouter)" is NOT here: Bazaarlink still serves it.
    "DeepSeek V4 Pro stable (LiteRouter)",
    "DeepSeek V4 Flash 0731 stable (LiteRouter)",
    "DeepSeek V4 Flash 0731 cheap (LiteRouter)",
    "DeepSeek V3.1 (LiteRouter)",
)


def _has_a_live_twin(provider) -> bool:
    family = provider.name.split(" (")[0]
    live = [p for p in CHAIN if p.name not in KNOWN_DEAD]
    return any(p.name.split(" (")[0] == family for p in live)


def test_every_route_to_a_dead_tier_has_a_live_twin_above_it():
    # Moving a dead route to the end is only safe if the MODEL is still
    # reachable higher up. Otherwise the move quietly demotes a whole model.
    # The exceptions are NAMED, because for them there is nothing higher up.
    dead = [p for p in CHAIN if p.name in KNOWN_DEAD]

    for provider in dead:
        if provider.name in NO_LIVE_ROUTE:
            continue
        family = provider.name.split(" (")[0]
        assert _has_a_live_twin(provider), (
            f"{provider.name} is dead and no live route to {family} remains"
        )


def test_the_no_live_route_list_does_not_outlive_its_reason():
    """An exception that names a tier which HAS a twin now is a lie.

    It would also hide a real gap: a name left here silences the rule above for
    that tier for ever, including after someone adds a live route to the model.
    """
    by_name = {p.name: p for p in CHAIN}

    for name in NO_LIVE_ROUTE:
        assert name in KNOWN_DEAD, f"{name} is excused but is not known dead"
        assert not _has_a_live_twin(by_name[name]), (
            f"{name} has a live route now - take it out of NO_LIVE_ROUTE"
        )


def test_only_the_slow_thinking_gemini_models_wait_20_seconds_on_every_key():
    slow = {"gemini-3.6-flash", "gemini-3.8-flash", "gemini-4-hydrogen"}
    seen = set()
    for tier in CHAIN:
        if tier.model in slow:
            assert tier.first_piece_seconds == 20.0, tier.name
            seen.add((tier.model, tier.api_key_env))
        else:
            assert tier.first_piece_seconds is None, tier.name
    assert seen == {(m, k) for m in slow for k in GOOGLE_KEYS}
