"""One row per tier: what the routes need to know about it (section 33).

WRITTEN BY A SCRIPT (scripts/routing/write_ratings.py) from the registry and the last
sittings; to add a tier, add its family in scripts/routing/names.py. `family` is the
name the bench measures it under.
strength 1-5: our own number (names.py, added_models.jsonl), in part based on
Artificial Analysis (https://artificialanalysis.ai), which does not endorse it.
seconds: the median of the valid calls; big_seconds: of the 4,000 and 20,000-token
calls. valid: the share of valid calls (30.0, 30.0, 0.3 = never measured). per_day:
calls a day of its quota pool, shared by the tiers on that pool. penalty 0..1: failed
calls in the test, one call at a time, a low rate a minute, a pool shared with other
users.
"""

from __future__ import annotations

from dataclasses import dataclass

from labpilot.llm.registry.google import GOOGLE_KEYS
from labpilot.llm.registry.order import CHAIN, KNOWN_DEAD


@dataclass(frozen=True, slots=True)
class Rating:
    family: str
    provider: str
    strength: int
    confidence: str
    seconds: float
    big_seconds: float
    valid: float
    per_day: int
    scarce: bool
    penalty: float


# Every tier, the dead ones too: a model that comes back needs no new row.
ALL: dict[str, Rating] = {
    "Beam Contributor (Bazaarlink)": Rating(
        "Beam", "bazaarlink", 2, "low", 5.7, 5.7, 1.0, 12, False, 0.1
    ),
    "DeepSeek Flash (Bazaarlink)": Rating(
        "DeepSeek Flash", "bazaarlink", 4, "low", 2.3, 5.1, 1.0, 12, False, 0.1
    ),
    "DeepSeek V4 Flash 0731 (Bazaarlink)": Rating(
        "DeepSeek V4 Flash 0731", "bazaarlink", 4, "low", 5.6, 5.9, 1.0, 10, False, 0.1
    ),
    "Glyph Cluster (Bazaarlink)": Rating(
        "Glyph Cluster", "bazaarlink", 2, "low", 13.3, 13.3, 0.67, 12, False, 0.43
    ),
    "Nemotron 3.5 Lightning (Bazaarlink)": Rating(
        "Nemotron 3.5 Lightning",
        "bazaarlink",
        2,
        "medium",
        18.5,
        18.5,
        1.0,
        12,
        False,
        0.1,
    ),
    "Qwen 3.7 Flash (Bazaarlink)": Rating(
        "Qwen 3.7 Flash", "bazaarlink", 3, "low", 1.9, 3.5, 1.0, 12, False, 0.1
    ),
    "Beam 1.0 (Cline)": Rating(
        "Beam", "cline", 2, "low", 30.0, 30.0, 0.3, 100, False, 0.8
    ),
    "GLM-5.3 Flash (Cline)": Rating(
        "GLM-5.3 Flash", "cline", 4, "high", 30.0, 30.0, 0.3, 100, False, 0.8
    ),
    "Laguna S 2.1 (Cline)": Rating(
        "Laguna S 2.1", "cline", 3, "low", 30.0, 30.0, 0.3, 100, False, 0.8
    ),
    "Nemotron 3.5 Lightning (Cline)": Rating(
        "Nemotron 3.5 Lightning", "cline", 2, "medium", 6.8, 12.9, 1.0, 100, False, 0.1
    ),
    "GPT-OSS 120B": Rating(
        "GPT-OSS 120B", "cloudflare", 1, "high", 7.8, 7.8, 1.0, 20, False, 0.15
    ),
    "Qwen3.8 27B": Rating(
        "Qwen3.8 27B", "cloudflare", 4, "high", 12.3, 5.7, 1.0, 20, False, 0.15
    ),
    "Gemini 3.1 Flash-Lite": Rating(
        "Gemini 3.1 Flash-Lite", "google", 2, "medium", 2.0, 2.5, 0.67, 500, False, 0.33
    ),
    "Gemini 3.5 Flash-Lite": Rating(
        "Gemini 3.5 Flash-Lite", "google", 3, "high", 2.9, 3.2, 1.0, 500, False, 0.0
    ),
    "Gemini 3.6 Flash": Rating(
        "Gemini 3.6 Flash", "google", 4, "medium", 18.4, 18.4, 0.67, 20, True, 0.33
    ),
    "Gemini 3.8 Flash": Rating(
        "Gemini 3.8 Flash", "google", 5, "high", 257.0, 367.0, 0.2, 20, True, 0.8
    ),
    "Gemini 4 Hydrogen": Rating(
        "Gemini 4 Hydrogen", "google", 5, "high", 4.7, 5.8, 0.3, 20, True, 0.7
    ),
    "Gemini Helium": Rating(
        "Gemini Helium", "google", 5, "high", 4.2, 9.8, 0.47, 20, True, 0.73
    ),
    "Gemma 4 26B A4B": Rating(
        "Gemma 4 26B", "google", 2, "medium", 2.5, 1.8, 0.5, 14400, False, 0.5
    ),
    "Gemma 4 31B": Rating(
        "Gemma 4 31B", "google", 1, "medium", 43.8, 24.7, 0.0, 14400, False, 1.0
    ),
    "GPT-OSS 120B (Groq)": Rating(
        "GPT-OSS 120B", "groq", 1, "high", 1.7, 26.7, 1.0, 333, False, 0.0
    ),
    "GPT-OSS 20B (Groq)": Rating(
        "GPT-OSS 20B", "groq", 1, "low", 0.8, 1.9, 0.67, 333, False, 0.33
    ),
    "Qwen3.8 27B (Groq)": Rating(
        "Qwen3.8 27B Groq", "groq", 4, "high", 0.9, 2.0, 1.0, 33, False, 0.0
    ),
    "DeepSeek V4 Flash (Kilo)": Rating(
        "DeepSeek V4 Flash", "kilo", 4, "medium", 30.0, 30.0, 0.3, 200, False, 0.8
    ),
    "ERNIE 5.5 Flash Preview (Kilo)": Rating(
        "ERNIE 5.5 Flash Preview", "kilo", 2, "low", 3.8, 4.0, 1.0, 200, False, 0.1
    ),
    "GLM-5.2 (Kilo)": Rating(
        "GLM-5.2", "kilo", 4, "low", 30.0, 30.0, 0.3, 200, False, 0.8
    ),
    "Inkling Small (Kilo)": Rating(
        "Inkling Small", "kilo", 2, "low", 30.0, 30.0, 0.3, 200, False, 0.8
    ),
    "Laguna S 2.1 (Kilo)": Rating(
        "Laguna S 2.1", "kilo", 3, "low", 30.0, 30.0, 0.3, 200, False, 0.8
    ),
    "Ling 3.1 Flash (Kilo)": Rating(
        "Ling 3.1 Flash", "kilo", 5, "high", 30.0, 30.0, 0.3, 200, False, 0.8
    ),
    "Nemotron 3 Super (Kilo)": Rating(
        "Nemotron 3 Super", "kilo", 2, "low", 30.0, 30.0, 0.3, 200, False, 0.8
    ),
    "Nemotron 3 Ultra (Kilo)": Rating(
        "Nemotron 3 Ultra", "kilo", 3, "high", 5.7, 4.9, 0.0, 250, False, 1.0
    ),
    "Nemotron 3.5 Lightning (Kilo)": Rating(
        "Nemotron 3.5 Lightning", "kilo", 2, "medium", 5.4, 5.5, 1.0, 250, False, 0.1
    ),
    "Nemotron 3.5 Super VL (Kilo)": Rating(
        "Nemotron 3.5 Super VL", "kilo", 3, "medium", 8.1, 11.9, 1.0, 250, False, 0.1
    ),
    "North Mini Code (Kilo)": Rating(
        "North Mini Code", "kilo", 1, "medium", 2.6, 9.2, 1.0, 200, False, 0.1
    ),
    "Qwen3.8 27B (Kilo)": Rating(
        "Qwen3.8 27B", "kilo", 4, "high", 30.0, 30.0, 0.3, 200, False, 0.8
    ),
    "Step 3.7 Flash (Kilo)": Rating(
        "Step 3.7 Flash", "kilo", 2, "low", 30.0, 30.0, 0.3, 200, False, 0.8
    ),
    "upstage/solar-mini-4-5-free (Kilo)": Rating(
        "solar-mini-4.5", "kilo", 4, "medium", 2.7, 3.3, 1.0, 250, False, 0.1
    ),
    "DeepSeek V3.1 (LiteRouter)": Rating(
        "DeepSeek V3.1", "literouter", 1, "low", 2.9, 2.8, 1.0, 3000, False, 0.1
    ),
    "DeepSeek V3.2 (LiteRouter)": Rating(
        "DeepSeek V3.2", "literouter", 2, "low", 3.6, 5.2, 1.0, 3000, False, 0.1
    ),
    "DeepSeek V4 Flash (LiteRouter)": Rating(
        "DeepSeek V4 Flash", "literouter", 4, "medium", 4.1, 4.0, 1.0, 3000, False, 0.1
    ),
    "DeepSeek V4 Flash 0731 (LiteRouter)": Rating(
        "DeepSeek V4 Flash 0731", "literouter", 4, "low", 9.9, 7.2, 1.0, 100, False, 0.1
    ),
    "DeepSeek V4 Flash 0731 cheap (LiteRouter)": Rating(
        "DeepSeek V4 Flash 0731",
        "literouter",
        4,
        "low",
        12.4,
        11.1,
        1.0,
        100,
        False,
        0.1,
    ),
    "DeepSeek V4 Flash 0731 stable (LiteRouter)": Rating(
        "DeepSeek V4 Flash 0731",
        "literouter",
        4,
        "low",
        30.0,
        30.0,
        0.3,
        100,
        False,
        0.8,
    ),
    "DeepSeek V4 Flash cheap (LiteRouter)": Rating(
        "DeepSeek V4 Flash", "literouter", 4, "medium", 19.0, 3.9, 1.0, 3000, False, 0.1
    ),
    "DeepSeek V4 Pro (LiteRouter)": Rating(
        "DeepSeek V4 Pro", "literouter", 4, "medium", 30.0, 30.0, 0.3, 100, False, 0.8
    ),
    "DeepSeek V4 Pro 0813 (LiteRouter)": Rating(
        "DeepSeek V4 Pro", "literouter", 4, "medium", 7.6, 16.6, 0.67, 3000, False, 0.43
    ),
    "DeepSeek V4 Pro cheap (LiteRouter)": Rating(
        "DeepSeek V4 Pro", "literouter", 4, "medium", 17.0, 38.9, 1.0, 3000, False, 0.1
    ),
    "DeepSeek V4 Pro stable (LiteRouter)": Rating(
        "DeepSeek V4 Pro", "literouter", 4, "medium", 30.0, 30.0, 0.3, 100, False, 0.8
    ),
    "DeepSeek V4.1 Flash (LiteRouter)": Rating(
        "DeepSeek V4.1 Flash", "literouter", 5, "high", 2.9, 3.4, 1.0, 3000, False, 0.1
    ),
    "DeepSeek V4.1 Flash 1017 (LiteRouter)": Rating(
        "DeepSeek V4.1 Flash", "literouter", 5, "high", 3.0, 2.9, 1.0, 3000, False, 0.1
    ),
    "DeepSeek V4.1 Flash 1214 (LiteRouter)": Rating(
        "DeepSeek V4.1 Flash",
        "literouter",
        5,
        "high",
        10.1,
        16.6,
        0.8,
        3000,
        False,
        0.3,
    ),
    "DeepSeek V4.1 Flash cheap (LiteRouter)": Rating(
        "DeepSeek V4.1 Flash", "literouter", 5, "high", 4.7, 7.0, 1.0, 3000, False, 0.1
    ),
    "DeepSeek V4.1 Flash stable (LiteRouter)": Rating(
        "DeepSeek V4.1 Flash", "literouter", 5, "high", 30.0, 30.0, 0.3, 100, False, 0.8
    ),
    "Ergo 1.0 (LiteRouter)": Rating(
        "Ergo 1.0", "literouter", 5, "high", 4.2, 5.6, 1.0, 3000, False, 0.1
    ),
    "GLM-5 (LiteRouter)": Rating(
        "GLM-5", "literouter", 3, "low", 30.0, 30.0, 0.3, 100, False, 0.8
    ),
    "GLM-5.1 (LiteRouter)": Rating(
        "GLM-5.1", "literouter", 3, "low", 30.0, 30.0, 0.3, 100, False, 0.8
    ),
    "GLM-5.1 cheap (LiteRouter)": Rating(
        "GLM-5.1", "literouter", 3, "low", 4.9, 4.6, 1.0, 3000, False, 0.1
    ),
    "GLM-5.2 (LiteRouter)": Rating(
        "GLM-5.2", "literouter", 4, "low", 30.0, 30.0, 0.3, 100, False, 0.8
    ),
    "GLM-5.2 cheap (LiteRouter)": Rating(
        "GLM-5.2", "literouter", 4, "low", 9.9, 17.6, 1.0, 3000, False, 0.1
    ),
    "GLM-5.3 Flash (LiteRouter)": Rating(
        "GLM-5.3 Flash", "literouter", 4, "high", 4.0, 3.4, 1.0, 3000, False, 0.1
    ),
    "GLM-5.3 Flash cheap (LiteRouter)": Rating(
        "GLM-5.3 Flash", "literouter", 4, "high", 3.0, 4.1, 1.0, 3000, False, 0.1
    ),
    "GLM-5.3 cheap (LiteRouter)": Rating(
        "GLM-5.3", "literouter", 5, "medium", 3.3, 6.1, 0.8, 3000, False, 0.3
    ),
    "GLM-5.4 (LiteRouter)": Rating(
        "GLM-5.4", "literouter", 5, "medium", 5.4, 5.7, 1.0, 3000, False, 0.1
    ),
    "GLM-5.4 cheap (LiteRouter)": Rating(
        "GLM-5.4", "literouter", 5, "medium", 3.2, 4.5, 1.0, 3000, False, 0.1
    ),
    "GPT-OSS 120B (LiteRouter)": Rating(
        "GPT-OSS 120B", "literouter", 1, "high", 2.0, 5.6, 1.0, 3000, False, 0.1
    ),
    "Hy3 (LiteRouter)": Rating(
        "Hy3", "literouter", 3, "low", 17.1, 17.1, 1.0, 100, False, 0.1
    ),
    "Hy4 Flash (LiteRouter)": Rating(
        "Hy4 Flash", "literouter", 4, "low", 9.2, 13.3, 1.0, 3000, False, 0.1
    ),
    "Kimi K2.6 cheap (LiteRouter)": Rating(
        "Kimi K2.6", "literouter", 3, "low", 9.7, 7.6, 0.83, 3000, False, 0.27
    ),
    "Kimi K2.7 Code cheap (LiteRouter)": Rating(
        "Kimi K2.7 Code", "literouter", 3, "low", 3.5, 4.2, 0.83, 3000, False, 0.27
    ),
    "Kimi K3 cheap (LiteRouter)": Rating(
        "Kimi K3", "literouter", 5, "low", 3.5, 5.2, 1.0, 3000, False, 0.1
    ),
    "Kimi K3.1 Pro cheap (LiteRouter)": Rating(
        "Kimi K3.1 Pro", "literouter", 5, "medium", 4.7, 4.7, 0.8, 100, False, 0.3
    ),
    "Kimi K3.2 Flash (LiteRouter)": Rating(
        "Kimi K3.2 Flash", "literouter", 5, "medium", 4.1, 4.3, 1.0, 100, False, 0.1
    ),
    "MiMo V2.6 Flash (LiteRouter)": Rating(
        "MiMo V2.6 Flash", "literouter", 4, "high", 30.0, 30.0, 0.3, 100, False, 0.8
    ),
    "MiniMax M2.7 (LiteRouter)": Rating(
        "MiniMax M2.7", "literouter", 3, "low", 6.6, 12.5, 1.0, 100, False, 0.1
    ),
    "MiniMax M3 (LiteRouter)": Rating(
        "MiniMax M3", "literouter", 3, "low", 30.0, 30.0, 0.3, 100, False, 0.8
    ),
    "MiniMax M3 cheap (LiteRouter)": Rating(
        "MiniMax M3", "literouter", 3, "low", 30.0, 30.0, 0.3, 100, False, 0.8
    ),
    "MiniMax M3.1 Flash (LiteRouter)": Rating(
        "MiniMax M3.1 Flash", "literouter", 5, "high", 9.7, 2.5, 1.0, 3000, False, 0.1
    ),
    "Mistral 5 Flash (LiteRouter)": Rating(
        "Mistral 5 Flash", "literouter", 5, "high", 5.7, 5.8, 1.0, 100, False, 0.1
    ),
    "Mistral 5 Nano (LiteRouter)": Rating(
        "Mistral 5 Nano", "literouter", 5, "medium", 4.2, 4.6, 1.0, 3000, False, 0.1
    ),
    "Mistral Large 3 (LiteRouter)": Rating(
        "Mistral Large 3", "literouter", 1, "low", 3.0, 3.5, 1.0, 3000, False, 0.1
    ),
    "Qwen3 Coder (LiteRouter)": Rating(
        "Qwen3 Coder", "literouter", 1, "low", 2.7, 4.3, 1.0, 100, False, 0.1
    ),
    "Qwen3 Coder Next (LiteRouter)": Rating(
        "Qwen3 Coder Next", "literouter", 1, "low", 2.6, 2.7, 1.0, 3000, False, 0.1
    ),
    "Qwen3 Next 80B (LiteRouter)": Rating(
        "Qwen3 Next 80B", "literouter", 1, "low", 2.9, 3.2, 1.0, 3000, False, 0.1
    ),
    "Qwen3.8 27B (LiteRouter)": Rating(
        "Qwen3.8 27B", "literouter", 4, "high", 11.9, 4.1, 0.78, 3000, False, 0.32
    ),
    "Qwen3.8 Flash (LiteRouter)": Rating(
        "Qwen3.8 Flash", "literouter", 4, "low", 13.9, 16.1, 1.0, 100, False, 0.1
    ),
    "Qwen3.8 Flash stable (LiteRouter)": Rating(
        "Qwen3.8 Flash", "literouter", 4, "low", 30.0, 30.0, 0.3, 100, False, 0.8
    ),
    "Qwen3.8 Max (LiteRouter)": Rating(
        "Qwen3.8 Max", "literouter", 4, "low", 6.5, 6.5, 1.0, 100, False, 0.1
    ),
    "Qwen4 35B A3B (LiteRouter)": Rating(
        "Qwen4 35B A3B", "literouter", 4, "high", 3.0, 3.5, 0.71, 3000, False, 0.39
    ),
    "deepseek-flash-cheap:free (LiteRouter)": Rating(
        "DeepSeek V4.1 Flash", "literouter", 5, "high", 3.9, 5.2, 1.0, 3000, False, 0.1
    ),
    "deepseek-flash:free (LiteRouter)": Rating(
        "DeepSeek V4.1 Flash", "literouter", 5, "high", 3.9, 5.2, 1.0, 3000, False, 0.1
    ),
    "glm-4.7-flash-heretic:free (LiteRouter)": Rating(
        "glm-4.7-flash-heretic",
        "literouter",
        3,
        "low",
        15.1,
        18.8,
        0.8,
        3000,
        False,
        0.3,
    ),
    "hy4.1-flash:free (LiteRouter)": Rating(
        "hy4.1-flash", "literouter", 4, "low", 18.6, 14.3, 1.0, 3000, False, 0.1
    ),
    "kimi-k3.2-flash-cheap:free (LiteRouter)": Rating(
        "Kimi K3.2 Flash", "literouter", 5, "medium", 4.4, 5.9, 1.0, 3000, False, 0.1
    ),
    "minimax-m2.5:free (LiteRouter)": Rating(
        "MiniMax M2.5", "literouter", 3, "low", 14.2, 10.4, 0.6, 3000, False, 0.5
    ),
    "Codestral": Rating(
        "Codestral", "mistral", 1, "low", 0.7, 2.8, 1.0, 1000, False, 0.3
    ),
    "Devstral 2": Rating(
        "Devstral 2", "mistral", 1, "low", 30.0, 30.0, 0.3, 1000, False, 0.7
    ),
    "Magistral Small": Rating(
        "Magistral Small", "mistral", 1, "low", 30.0, 30.0, 0.3, 1000, False, 0.7
    ),
    "Ministral 14B": Rating(
        "Ministral 14B", "mistral", 1, "low", 1.0, 2.4, 1.0, 1000, False, 0.3
    ),
    "Ministral 8B": Rating(
        "Ministral 8B", "mistral", 1, "low", 1.8, 2.0, 1.0, 500, False, 0.3
    ),
    "Mistral Medium": Rating(
        "Mistral Medium", "mistral", 2, "low", 30.0, 30.0, 0.3, 1000, False, 0.7
    ),
    "Mistral Nemo": Rating(
        "Ministral 8B", "mistral", 1, "low", 1.5, 23.6, 1.0, 500, False, 0.3
    ),
    "DeepSeek V4 Flash": Rating(
        "DeepSeek V4 Flash", "openrouter", 4, "medium", 30.0, 30.0, 0.3, 17, False, 0.8
    ),
    "GLM-5.2": Rating(
        "GLM-5.2", "openrouter", 4, "low", 30.0, 30.0, 0.3, 17, False, 0.8
    ),
    "GLM-5.3 (OpenRouter)": Rating(
        "GLM-5.3", "openrouter", 5, "medium", 30.0, 30.0, 0.3, 17, False, 0.8
    ),
    "Nemotron 3 Super": Rating(
        "Nemotron 3 Super", "openrouter", 2, "low", 30.0, 30.0, 0.3, 17, False, 0.8
    ),
    "Nemotron 3 Ultra": Rating(
        "Nemotron 3 Ultra", "openrouter", 3, "high", 6.6, 6.9, 0.25, 25, False, 0.85
    ),
    "North Mini Code": Rating(
        "North Mini Code", "openrouter", 1, "medium", 2.2, 3.2, 1.0, 17, False, 0.1
    ),
    "recursive/flint-v1.1:free (OpenRouter)": Rating(
        "flint-v1.1", "openrouter", 3, "low", 27.6, 46.2, 1.0, 25, False, 0.1
    ),
    "DeepSeek V4 Flash (OrcaRouter)": Rating(
        "DeepSeek V4 Flash", "orcarouter", 4, "medium", 4.8, 4.9, 1.0, 17, False, 0.05
    ),
    "DeepSeek V4.1 Flash (OrcaRouter)": Rating(
        "DeepSeek V4.1 Flash", "orcarouter", 5, "high", 3.8, 4.4, 1.0, 17, False, 0.05
    ),
    "DeepSeek V4.1 Flash 1214 (OrcaRouter)": Rating(
        "DeepSeek V4.1 Flash", "orcarouter", 5, "high", 3.8, 4.5, 1.0, 25, False, 0.05
    ),
    "GLM-5.3 Flash (OrcaRouter)": Rating(
        "GLM-5.3 Flash", "orcarouter", 4, "high", 8.1, 20.6, 1.0, 25, False, 0.05
    ),
    "Hy3 (OrcaRouter)": Rating(
        "Hy3", "orcarouter", 3, "low", 30.0, 30.0, 0.3, 17, False, 0.75
    ),
    "Hy4 preview (OrcaRouter)": Rating(
        "Hy4", "orcarouter", 5, "high", 29.8, 35.4, 1.0, 83, False, 0.05
    ),
    "Gemma 4 31B (Requesty)": Rating(
        "Gemma 4 31B", "requesty", 1, "medium", 11.2, 11.9, 0.8, 100, False, 0.3
    ),
    "Ling 3.1 Flash (Requesty)": Rating(
        "Ling 3.1 Flash", "requesty", 5, "high", 5.0, 6.8, 1.0, 67, False, 0.1
    ),
    "Muse Glimmer 30B (Requesty)": Rating(
        "Muse Glimmer 30B", "requesty", 2, "medium", 99.0, 138.2, 0.8, 67, False, 0.3
    ),
    "Nemotron 3 Ultra (Requesty)": Rating(
        "Nemotron 3 Ultra", "requesty", 3, "high", 8.2, 9.6, 0.0, 100, False, 1.0
    ),
    "DeepSeek V4 Flash (Routeway)": Rating(
        "DeepSeek V4 Flash", "routeway", 4, "medium", 30.0, 30.0, 0.3, 29, False, 0.9
    ),
    "Gemma 4 26B A4B Chimerax (Routeway)": Rating(
        "Gemma 26B Chimerax", "routeway", 2, "low", 4.5, 4.6, 1.0, 33, False, 0.2
    ),
    "Gemma 4 26B A4B Darksoul (Routeway)": Rating(
        "Gemma 26B Darksoul", "routeway", 2, "low", 2.4, 5.7, 0.67, 33, False, 0.53
    ),
    "Gemma 4 26B A4B Luminous (Routeway)": Rating(
        "Gemma 26B Luminous", "routeway", 2, "low", 2.1, 4.8, 1.0, 33, False, 0.2
    ),
    "Gemma 4 26B A4B MeroMero (Routeway)": Rating(
        "Gemma 26B MeroMero", "routeway", 2, "low", 3.1, 8.0, 1.0, 33, False, 0.2
    ),
    "Gemma 4 26B A4B Moonlight (Routeway)": Rating(
        "Gemma 26B Moonlight", "routeway", 2, "low", 3.2, 2.7, 0.75, 33, False, 0.45
    ),
    "Gemma 4 26B A4B Musica (Routeway)": Rating(
        "Gemma 26B Musica", "routeway", 2, "low", 3.6, 26.6, 0.67, 33, False, 0.53
    ),
    "MiniMax M3.1 Flash (Routeway)": Rating(
        "MiniMax M3.1 Flash", "routeway", 5, "high", 9.7, 10.7, 1.0, 29, False, 0.2
    ),
    "Muse Glimmer 30B (Routeway)": Rating(
        "Muse Glimmer 30B", "routeway", 2, "medium", 30.0, 30.0, 0.3, 29, False, 0.9
    ),
    "DeepSeek V4 Flash (Token Harbor)": Rating(
        "DeepSeek V4 Flash", "token_harbor", 4, "medium", 4.7, 6.1, 1.0, 32, False, 0.0
    ),
    "DeepSeek V4.1 Flash (Token Harbor)": Rating(
        "DeepSeek V4.1 Flash", "token_harbor", 5, "high", 4.2, 4.1, 1.0, 32, False, 0.0
    ),
    "MiMo V2.5 (Token Harbor)": Rating(
        "MiMo V2.5", "token_harbor", 4, "low", 5.5, 5.5, 1.0, 32, False, 0.0
    ),
    "MiMo V2.6 Flash (Token Harbor)": Rating(
        "MiMo V2.6 Flash", "token_harbor", 4, "high", 5.8, 5.8, 0.8, 32, False, 0.2
    ),
}

# A model whose line a person deleted from added_models.jsonl has no tier any more: its
# row says nothing until the job writes this file again.
for _name in set(ALL) - {t.name for t in CHAIN}:
    del ALL[_name]

# The same Google model on another key is ANOTHER ACCOUNT of the same model (its own
# quota, D113), not another model, so its rating is copied, never written again. A
# new key in GOOGLE_KEYS needs no change here.
for _name, _row in list(ALL.items()):
    if _row.provider == "google":
        for _n in range(2, len(GOOGLE_KEYS) + 1):
            ALL[f"{_name} (key {_n})"] = _row

# What the routes read: the live tiers.
RATINGS = {name: row for name, row in ALL.items() if name not in KNOWN_DEAD}
