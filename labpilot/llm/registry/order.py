"""The order of every tier: CHAIN. Which of them are dead is in state.py.

The order below is written by hand. The models that the weekly job added stand at the
Place of their strength.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterable
from typing import NamedTuple

from labpilot.llm.gemini import GeminiProvider
from labpilot.llm.openai_compatible import OpenAICompatibleProvider
from labpilot.llm.registry.added import ADDED, AddedModel, tiers_of
from labpilot.llm.registry.bazaarlink import (
    BAZAARLINK_BEAM_CONTRIBUTOR,
    BAZAARLINK_DEEPSEEK_FLASH,
    BAZAARLINK_DEEPSEEK_V4_FLASH_0731,
    BAZAARLINK_GLYPH_CLUSTER,
    BAZAARLINK_NEMOTRON_3_5_LIGHTNING,
    BAZAARLINK_QWEN_3_7_FLASH,
)
from labpilot.llm.registry.cline import (
    CLINE_BEAM_1_0,
    CLINE_GLM_5_3_FLASH,
    CLINE_LAGUNA_S_2_1,
    CLINE_NEMOTRON_3_5_LIGHTNING,
)
from labpilot.llm.registry.cloudflare import GPT_OSS_120B, QWEN_3_8_27B
from labpilot.llm.registry.google import (
    GEMINI_3_1_FLASH_LITE,
    GEMINI_3_5_FLASH_LITE,
    GEMINI_3_6_FLASH,
    GEMINI_3_8_FLASH,
    GEMINI_4_HYDROGEN,
    GEMINI_HELIUM,
    GEMMA_4_26B,
    GEMMA_4_31B,
    _other_accounts,
)
from labpilot.llm.registry.groq import (
    GPT_OSS_20B_GROQ,
    GPT_OSS_120B_GROQ,
    QWEN_3_8_27B_GROQ,
)
from labpilot.llm.registry.kilo import (
    KILO_DEEPSEEK_V4_FLASH,
    KILO_ERNIE_5_5_FLASH_PREVIEW,
    KILO_GLM_5_2,
    KILO_INKLING_SMALL,
    KILO_LAGUNA_S_2_1,
    KILO_LING_3_1_FLASH,
    KILO_NEMOTRON_3_5_LIGHTNING,
    KILO_NEMOTRON_3_5_SUPER_VL,
    KILO_NEMOTRON_3_SUPER,
    KILO_NEMOTRON_3_ULTRA,
    KILO_NORTH_MINI_CODE,
    KILO_QWEN_3_8_27B,
    KILO_STEP_3_7_FLASH,
)
from labpilot.llm.registry.literouter import (
    LITEROUTER_DEEPSEEK_V3_1,
    LITEROUTER_DEEPSEEK_V3_2,
    LITEROUTER_DEEPSEEK_V4_1_FLASH,
    LITEROUTER_DEEPSEEK_V4_1_FLASH_1017,
    LITEROUTER_DEEPSEEK_V4_1_FLASH_1214,
    LITEROUTER_DEEPSEEK_V4_1_FLASH_CHEAP,
    LITEROUTER_DEEPSEEK_V4_1_FLASH_STABLE,
    LITEROUTER_DEEPSEEK_V4_FLASH,
    LITEROUTER_DEEPSEEK_V4_FLASH_0731,
    LITEROUTER_DEEPSEEK_V4_FLASH_0731_CHEAP,
    LITEROUTER_DEEPSEEK_V4_FLASH_0731_STABLE,
    LITEROUTER_DEEPSEEK_V4_FLASH_CHEAP,
    LITEROUTER_DEEPSEEK_V4_PRO,
    LITEROUTER_DEEPSEEK_V4_PRO_0813,
    LITEROUTER_DEEPSEEK_V4_PRO_CHEAP,
    LITEROUTER_DEEPSEEK_V4_PRO_STABLE,
    LITEROUTER_ERGO_1_0,
    LITEROUTER_GLM_5,
    LITEROUTER_GLM_5_1,
    LITEROUTER_GLM_5_1_CHEAP,
    LITEROUTER_GLM_5_2,
    LITEROUTER_GLM_5_2_CHEAP,
    LITEROUTER_GLM_5_3_CHEAP,
    LITEROUTER_GLM_5_3_FLASH,
    LITEROUTER_GLM_5_3_FLASH_CHEAP,
    LITEROUTER_GLM_5_4,
    LITEROUTER_GLM_5_4_CHEAP,
    LITEROUTER_GPT_OSS_120B,
    LITEROUTER_HY3,
    LITEROUTER_HY4_FLASH,
    LITEROUTER_KIMI_K2_6,
    LITEROUTER_KIMI_K2_7_CODE,
    LITEROUTER_KIMI_K3_1_PRO_CHEAP,
    LITEROUTER_KIMI_K3_2_FLASH,
    LITEROUTER_KIMI_K3_CHEAP,
    LITEROUTER_MIMO_V2_6_FLASH,
    LITEROUTER_MINIMAX_M2_7,
    LITEROUTER_MINIMAX_M3,
    LITEROUTER_MINIMAX_M3_1_FLASH,
    LITEROUTER_MINIMAX_M3_CHEAP,
    LITEROUTER_MISTRAL_5_FLASH,
    LITEROUTER_MISTRAL_5_NANO,
    LITEROUTER_MISTRAL_LARGE_3,
    LITEROUTER_QWEN3_CODER,
    LITEROUTER_QWEN3_CODER_NEXT,
    LITEROUTER_QWEN3_NEXT_80B,
    LITEROUTER_QWEN4_35B,
    LITEROUTER_QWEN_3_8_27B,
    LITEROUTER_QWEN_3_8_FLASH,
    LITEROUTER_QWEN_3_8_FLASH_STABLE,
    LITEROUTER_QWEN_3_8_MAX,
)
from labpilot.llm.registry.mistral import (
    CODESTRAL,
    DEVSTRAL_2,
    MAGISTRAL_SMALL,
    MINISTRAL_8B,
    MINISTRAL_14B,
    MISTRAL_MEDIUM,
    MISTRAL_NEMO,
)
from labpilot.llm.registry.openrouter import (
    DEEPSEEK_V4_FLASH,
    GLM_5_2,
    GLM_5_3,
    NEMOTRON_3_SUPER,
    NEMOTRON_3_ULTRA,
    NORTH_MINI_CODE,
)
from labpilot.llm.registry.orcarouter import (
    ORCAROUTER_DEEPSEEK_V4_1_FLASH,
    ORCAROUTER_DEEPSEEK_V4_1_FLASH_1214,
    ORCAROUTER_DEEPSEEK_V4_FLASH,
    ORCAROUTER_GLM_5_3_FLASH,
    ORCAROUTER_HY3,
    ORCAROUTER_HY4_PREVIEW,
)
from labpilot.llm.registry.requesty import (
    REQUESTY_GEMMA_4_31B,
    REQUESTY_LING_3_1_FLASH,
    REQUESTY_MUSE_GLIMMER,
    REQUESTY_NEMOTRON_3_ULTRA,
)
from labpilot.llm.registry.routeway import (
    ROUTEWAY_DEEPSEEK_V4_FLASH,
    ROUTEWAY_GEMMA_VARIANTS,
    ROUTEWAY_MINIMAX_M3_1_FLASH,
    ROUTEWAY_MUSE_GLIMMER,
)
from labpilot.llm.registry.state import DEAD, model_name
from labpilot.llm.registry.state import NOT_TRUSTED as NOT_TRUSTED_
from labpilot.llm.registry.token_harbor import (
    TOKEN_HARBOR_DEEPSEEK_V4_1_FLASH,
    TOKEN_HARBOR_DEEPSEEK_V4_FLASH,
    TOKEN_HARBOR_MIMO_V2_5,
    TOKEN_HARBOR_MIMO_V2_6_FLASH,
)


def _ordered(*providers: GeminiProvider | OpenAICompatibleProvider):
    """Tier is the POSITION, never a number somebody typed.

    Reordering CHAIN without renumbering `tier=` was a real bug on 2026-08-11:
    the tuple was put in the right order while the fields kept their old
    values, so the chain read 2, 2, 3, 1, 4, 6 and only an invariant test
    noticed. Deriving it here makes that class of bug impossible rather than
    merely tested for.
    """
    return tuple(
        dataclasses.replace(provider, tier=position)
        for position, provider in enumerate(providers, 1)
    )


class Place(NamedTuple):
    """Here come the models of added_models.jsonl with this strength (D195)."""

    strength: int


# Each Google model appears once on EVERY account (GOOGLE_KEYS), adjacent. Adjacency
# is right here for the same reason the 2026-08-16 rewrite made it harmless: a
# spent pool is skipped for free, so a twin costs nothing when the first key
# still works and is the strongest available model when it does not. Ordering
# by capability then means "the same model on another account" beats
# "a weaker model on this one".
_BY_CAPABILITY = (
    # GLM-5.3 Flash on two gateways (its Cline route is KNOWN_DEAD since
    # 2026-11-03). OrcaRouter's route of it is in NOT_TRUSTED, at the tail.
    LITEROUTER_GLM_5_3_FLASH,
    LITEROUTER_GLM_5_3_FLASH_CHEAP,
    # MOVED UP 2026-11-08 on AA v5.0.1 (one page, one index, read from a
    # screenshot of the live chart): DeepSeek V4.1 Flash 1017 = 33, ahead of
    # Gemini 3.8 Flash (31) by two points, so a real gap and not a tie.
    # ADDED 2026-12-23, by the scores beside them in literouter.py.
    LITEROUTER_KIMI_K3_1_PRO_CHEAP,
    LITEROUTER_GLM_5_4,
    LITEROUTER_GLM_5_4_CHEAP,
    LITEROUTER_MISTRAL_5_FLASH,
    LITEROUTER_ERGO_1_0,
    LITEROUTER_KIMI_K3_CHEAP,
    LITEROUTER_MISTRAL_5_NANO,
    # ADDED 2026-12-23: the 1214 build. Artificial Analysis articles of December say
    # 38 (index v5.1) and 40.6 against 32.4 for the 1017 build (an older index), so
    # it goes before it. LiteRouter first: OrcaRouter allows 50 calls a day.
    LITEROUTER_DEEPSEEK_V4_1_FLASH_1214,
    ORCAROUTER_DEEPSEEK_V4_1_FLASH_1214,
    LITEROUTER_DEEPSEEK_V4_1_FLASH_1017,
    # GLM-5.3 is 32 on index v5, the same as the 1017 build above it.
    GLM_5_3,
    LITEROUTER_GLM_5_3_CHEAP,
    # ADDED 2026-11-16: Hy4 preview on OrcaRouter answered 5 of 5 probes in 5.8 to
    # 7.0 s, and it has its OWN OrcaRouter allowance (50 a minute, 250 a day).
    # Its score is NOT settled: the v5.0.1 chart read on 2026-11-08 showed a "Hy4"
    # at 35, but whether that is this preview build is not proven, and 30.3 found
    # no score for the preview. So it goes just under the two models that are
    # scored on that page above it, and it is in no score table. Move it by the
    # live AA page.
    ORCAROUTER_HY4_PREVIEW,
    # ADDED 2026-12-23: Gemini Helium, 55 at its highest effort and 50 at the default
    # one on Artificial Analysis v5.1 (its article of 2026-12-18), like Hydrogen.
    GEMINI_HELIUM,
    *_other_accounts(GEMINI_HELIUM),
    GEMINI_4_HYDROGEN,
    *_other_accounts(GEMINI_4_HYDROGEN),
    GEMINI_3_8_FLASH,
    *_other_accounts(GEMINI_3_8_FLASH),
    # ADDED 2026-11-02: Ling 3.1 Flash, AA v4.3.2 = 41 (a tie with Gemini 3.8
    # Flash), 2 s on both routes. On v5.0.1 it is 30 against Gemini 3.8's 31, still
    # a tie. (Kilo's route answers 404 since 2026-11-15 and waits in KNOWN_DEAD.)
    REQUESTY_LING_3_1_FLASH,
    # Gemini 3.7 Flash is NOT in the chain: Google redirects it to 3.8 (the reply's
    # modelVersion says "gemini-3.8-flash", checked 2026-11-16), so it was the
    # same model a second time under a different quota name.
    # MiniMax M3.1 Flash: AA v4.3.2 = 43 (a tie with Ling 41) but v5.0.1 = 29
    # (index v5 dropped GDPval), two points under Gemini 3.8 (31). It was first
    # at position 4 on the v4.3.2 number; both indexes agree it belongs after the
    # Gemini 3.8 and Ling tiers and before DeepSeek V4.1 Flash. LiteRouter's route
    # first: its 1M window can hold a report, Routeway's 42,000 never can and it
    # answers in about 30 s.
    LITEROUTER_MINIMAX_M3_1_FLASH,
    ROUTEWAY_MINIMAX_M3_1_FLASH,
    # --- ADDED 2026-10-11: DeepSeek on LiteRouter, by AA v4.3.2 -------------
    # V4.1 Flash (39) ties Gemini 3.7 Flash, and 3.7 is now served by 3.8 (41),
    # so it goes after the pair. Each "-stable" and "-cheap" id follows its base.
    # (The stable id, V4 Pro and the plain V4 Flash left the free list on
    # 2026-11-02 and wait in KNOWN_DEAD.) OrcaRouter's V4.1 Flash is in
    # NOT_TRUSTED.
    Place(5),
    # ADDED 2026-11-16: Token Harbor's route first. The same model (AA 39), 2.8 to
    # 3.8 s on 5 of 5, 60 requests a minute and no concurrency limit, where
    # LiteRouter takes one request at a time and waits 8 s between calls.
    TOKEN_HARBOR_DEEPSEEK_V4_1_FLASH,
    LITEROUTER_DEEPSEEK_V4_1_FLASH,
    LITEROUTER_DEEPSEEK_V4_1_FLASH_CHEAP,
    # REVIVED 2026-11-08: V4 Pro cheap answers again (V4 Pro is 36, between the
    # V4.1 Flash ids above and the V4 Flash ids below). Only the cheap id is on
    # the free list; the plain V4 Pro and the V4.1 Flash stable id stay dead.
    LITEROUTER_DEEPSEEK_V4_PRO_CHEAP,
    # ADDED 2026-11-15: two more builds of V4 Pro, after its cheap id.
    LITEROUTER_DEEPSEEK_V4_PRO_0813,
    # --- ADDED 2026-09-19, placed on TWO independent sources ---------------
    # DeepSeek first of the three: it and Qwen TIE on AA (35 vs 34, inside
    # the +-1 interval), Qwen wins Code Arena by 13 Elo, and DeepSeek is
    # FIVE TIMES faster (211.9 tok/s against 43.1) with a 1.05M context and
    # no per-day neuron budget. A 13-Elo coding edge does not buy a 5x
    # slowdown when generation is already 98.2% of an answer.
    #
    # Its two ORIGINAL routes died on 2026-09-23 and wait at the END of the
    # chain; the LiteRouter and Routeway ones followed on 2026-11-02.
    # REVIVED 2026-11-08: the plain V4 Flash id is free again; each "-cheap" and
    # "-stable" id follows its base.
    # ADDED 2026-11-16: Token Harbor's route of the same model first (5 of 5).
    TOKEN_HARBOR_DEEPSEEK_V4_FLASH,
    LITEROUTER_DEEPSEEK_V4_FLASH,
    LITEROUTER_DEEPSEEK_V4_FLASH_CHEAP,
    LITEROUTER_DEEPSEEK_V4_FLASH_0731,
    LITEROUTER_DEEPSEEK_V4_FLASH_0731_CHEAP,
    # ADDED 2026-12-23, UNSCORED (no Artificial Analysis number was found for them).
    LITEROUTER_QWEN_3_8_MAX,
    LITEROUTER_KIMI_K3_2_FLASH,
    LITEROUTER_HY4_FLASH,
    # ADDED 2026-11-16: MiMo V2.6 Flash = 27 on the AA v5.0.1 chart, two points
    # under MiniMax M3.1 Flash (29) and seven over Qwen3.8 27B (20). Its LiteRouter
    # route left the free list on 2026-11-15, so this is its only route.
    TOKEN_HARBOR_MIMO_V2_6_FLASH,
    # Then the coding specialist. It ties Gemini 3.6 Flash on general
    # intelligence and beats it by 56 Elo on code, which is the task this
    # project actually does - so it goes above it.
    # (Qwen3.8 Flash and MiMo V2.6 Flash left LiteRouter's free list on
    # 2026-11-15 and wait in KNOWN_DEAD.)
    QWEN_3_8_27B,
    # ADJACENT, for the same reason the Google twins are: once Cloudflare's
    # neurons are gone the strongest thing still available is the same model
    # on Groq, not a weaker one. It can never serve a report (8,000 tokens a
    # MINUTE), and _check_fits refuses it locally for free.
    QWEN_3_8_27B_GROQ,
    LITEROUTER_QWEN_3_8_27B,
    LITEROUTER_QWEN4_35B,
    LITEROUTER_GLM_5_2_CHEAP,
    LITEROUTER_QWEN_3_8_FLASH,
    Place(4),
    GEMINI_3_6_FLASH,
    *_other_accounts(GEMINI_3_6_FLASH),
    # Gemini 3.5 Flash is NOT in the chain either: Google redirects it to 3.6
    # (modelVersion "gemini-3.6-flash", checked 2026-11-16).
    # (Beam 1.0 on Cline answers 402 since 2026-11-15 and waits in KNOWN_DEAD.)
    KILO_NEMOTRON_3_ULTRA,
    NEMOTRON_3_ULTRA,
    REQUESTY_NEMOTRON_3_ULTRA,
    GEMINI_3_5_FLASH_LITE,
    *_other_accounts(GEMINI_3_5_FLASH_LITE),
    # AA 23, a tie with Flash-Lite, which has a measured allowance. (Hy3 has no
    # trusted route: LiteRouter's is dead and OrcaRouter's is in NOT_TRUSTED.)
    LITEROUTER_MINIMAX_M2_7,
    LITEROUTER_HY3,
    LITEROUTER_KIMI_K2_6,
    LITEROUTER_KIMI_K2_7_CODE,
    LITEROUTER_GLM_5_1_CHEAP,
    Place(3),
    # (Muse Glimmer has no trusted route: both Requesty's and Routeway's are in
    # NOT_TRUSTED, 2026-11-16.)
    # Gemma 4 26B A4B, AA 17. Moved to NOT_TRUSTED on 2026-11-17 and BACK to
    # trusted the same day (the user's rule: trusted in 2 of 3 sittings; it
    # failed 0 of 2, then passed 5 of 5, then passed 4 of 5).
    GEMMA_4_26B,
    *_other_accounts(GEMMA_4_26B),
    # AA 16 (an estimate) sits between the Gemma 26B (17) and the 31B (15).
    LITEROUTER_DEEPSEEK_V3_2,
    # MOVED UP 2026-11-15 from the unscored tiers. Both routes answered the smoke
    # test (Kilo 6.4 s, Cline 3.6 s) and Cline's is its ONLY usable free model
    # now. Its score is NOT settled: Artificial Analysis's launch article says 24,
    # comparison pages say 13 and 16, and the model page says 6. 16 (the middle
    # reading that is not the outlier) puts it level with DeepSeek V3.2 and just
    # above the Gemma 4 31B (15). Kilo first (200 an hour), Cline second (no
    # published quota). Move it by the live AA page, not by this guess.
    KILO_NEMOTRON_3_5_LIGHTNING,
    CLINE_NEMOTRON_3_5_LIGHTNING,
    BAZAARLINK_NEMOTRON_3_5_LIGHTNING,
    # (Gemma 4 31B on Google moved to NOT_TRUSTED on 2026-11-17. Requesty's route
    # of it answered 5 of 5 in 8 to 11 s, so it stays trusted.)
    REQUESTY_GEMMA_4_31B,
    # ADDED 2026-10-18, UNSCORED, so below the measured Gemma 4 31B. Qwen first:
    # it is the fast one (3s against 6-12s) and its tools, JSON and big prompts
    # are all tested. Both serve small jobs only - see BAZAARLINK above.
    BAZAARLINK_QWEN_3_7_FLASH,
    BAZAARLINK_DEEPSEEK_V4_FLASH_0731,
    # ADDED 2026-12-23, UNSCORED: Bazaarlink does not say which DeepSeek build it
    # serves, nor who made Glyph Cluster.
    BAZAARLINK_DEEPSEEK_FLASH,
    BAZAARLINK_BEAM_CONTRIBUTOR,
    BAZAARLINK_GLYPH_CLUSTER,
    # The job adds nothing below 3; a person may lower a strength in the file.
    Place(2),
    # ADDED 2026-10-23, UNSCORED: see MINISTRAL_8B. Best recall first. Codestral
    # joined them 2026-11-02.
    MINISTRAL_8B,
    MISTRAL_NEMO,
    MINISTRAL_14B,
    CODESTRAL,
    # ADDED 2026-11-02, UNSCORED: AA shows 6 to 24 for Nemotron 3.5 Lightning
    # depending on the page, and none of the Qwen3 Coder pages is on v4.3.2.
    LITEROUTER_QWEN3_CODER_NEXT,
    LITEROUTER_QWEN3_CODER,
    LITEROUTER_QWEN3_NEXT_80B,
    LITEROUTER_DEEPSEEK_V3_1,
    # ADDED 2026-11-16, UNSCORED (no AA page was found for MiMo V2.5).
    TOKEN_HARBOR_MIMO_V2_5,
    # ADDED 2026-12-02 at the user's request, UNSCORED (Kilo's free list of that
    # day; no AA page was read). Probed with the speed check; move them by it.
    KILO_NEMOTRON_3_5_SUPER_VL,
    KILO_ERNIE_5_5_FLASH_PREVIEW,
    # UNSCORED community finetunes, below the measured Gemma 4 31B on purpose.
    *ROUTEWAY_GEMMA_VARIANTS,
    KILO_NORTH_MINI_CODE,
    NORTH_MINI_CODE,
    GPT_OSS_120B,
    LITEROUTER_GPT_OSS_120B,
    GPT_OSS_120B_GROQ,
    GPT_OSS_20B_GROQ,
    GEMINI_3_1_FLASH_LITE,
    *_other_accounts(GEMINI_3_1_FLASH_LITE),
    Place(1),
    # Unscored and the worst on the one question asked of it, so it goes
    # last of the unscored. Then the weakest scored tier we have (AA 9).
    # (Mistral Large 3 left LiteRouter's free list on 2026-11-15.)
    LITEROUTER_MISTRAL_LARGE_3,
    GEMMA_4_31B,
    *_other_accounts(GEMMA_4_31B),
    ORCAROUTER_GLM_5_3_FLASH,
    ORCAROUTER_DEEPSEEK_V4_1_FLASH,
    ORCAROUTER_DEEPSEEK_V4_FLASH,
    ORCAROUTER_HY3,
    REQUESTY_MUSE_GLIMMER,
    ROUTEWAY_MUSE_GLIMMER,
    # Models that were dead when this order was last read by a person. Kilo before
    # its OpenRouter twin, so the day one comes back the order is right.
    CLINE_GLM_5_3_FLASH,
    LITEROUTER_DEEPSEEK_V4_1_FLASH_STABLE,
    LITEROUTER_DEEPSEEK_V4_PRO,
    LITEROUTER_DEEPSEEK_V4_PRO_STABLE,
    ROUTEWAY_DEEPSEEK_V4_FLASH,
    LITEROUTER_DEEPSEEK_V4_FLASH_0731_STABLE,
    LITEROUTER_GLM_5_2,
    LITEROUTER_MINIMAX_M3,
    LITEROUTER_MINIMAX_M3_CHEAP,
    LITEROUTER_GLM_5,
    LITEROUTER_GLM_5_1,
    CLINE_LAGUNA_S_2_1,
    KILO_LAGUNA_S_2_1,
    KILO_QWEN_3_8_27B,
    KILO_INKLING_SMALL,
    KILO_STEP_3_7_FLASH,
    KILO_NEMOTRON_3_SUPER,
    NEMOTRON_3_SUPER,
    KILO_GLM_5_2,
    GLM_5_2,
    KILO_DEEPSEEK_V4_FLASH,
    DEEPSEEK_V4_FLASH,
    MISTRAL_MEDIUM,
    MAGISTRAL_SMALL,
    DEVSTRAL_2,
    LITEROUTER_QWEN_3_8_FLASH_STABLE,
    LITEROUTER_MIMO_V2_6_FLASH,
    CLINE_BEAM_1_0,
    KILO_LING_3_1_FLASH,
)


# The larger free allowance first, for two routes of one model: Kilo gives 200 calls an
# hour and OpenRouter 50 a day.
_LATE = ("OPENROUTER",)


def _with_added(models: Iterable[AddedModel]) -> tuple:
    """The order above, with each added model at the Place of its strength."""
    models = sorted(models, key=lambda m: m.provider in _LATE)
    tiers: list = []
    for item in _BY_CAPABILITY:
        if isinstance(item, Place):
            for model in models:
                if model.strength == item.strength:
                    tiers += tiers_of(model)
        else:
            tiers.append(item)
    return tuple(tiers)


def _in(tiers: tuple, names: Iterable[str]) -> tuple:
    """The tiers that a list of state.py names, on every key."""
    return tuple(p for p in tiers if model_name(p.name) in names)


def chain_of(
    models: Iterable[AddedModel], not_trusted: Iterable[str], dead: Iterable[str]
) -> tuple[tuple, tuple[str, ...], tuple[str, ...]]:
    """(CHAIN, NOT_TRUSTED, KNOWN_DEAD) for these added models and these states.

    Trusted tiers first, then the ones that answer sometimes, then the dead ones, each
    group in the order above. Which tier is in which group is said in state.py ONLY: a
    dead tier near the top would cost a request on every report. The weekly job calls
    this with the state it proposes.
    """
    tiers = _with_added(models)
    flaky, gone = _in(tiers, not_trusted), _in(tiers, dead)
    left_out = {*not_trusted, *dead}
    return (
        _ordered(
            *(p for p in tiers if model_name(p.name) not in left_out), *flaky, *gone
        ),
        tuple(p.name for p in flaky),
        tuple(p.name for p in gone),
    )


CHAIN, NOT_TRUSTED, KNOWN_DEAD = chain_of(ADDED, NOT_TRUSTED_, DEAD)
