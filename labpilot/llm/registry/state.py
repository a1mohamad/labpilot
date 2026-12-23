"""Which models are dead, and which ones answer only sometimes. One line for each.

The weekly model update (scripts/routing/weekly.py, D185) proposes changes to this
file in a pull request. To correct it by hand, move or delete ONE line: the order
of CHAIN and the routes follow from it, nothing else has to be edited.

A name is the name of the tier without " (key 2)": a line holds for the model on
every Google key. The text beside it is the reason, for the person who reads it.

NOT_TRUSTED (the user's rule, 2026-11-16): the model is not dead, because it does
answer sometimes, but no route can count on it. The rule is about RELIABILITY and
not about the size of the quota. A sitting is good when at least 4 of 5 calls are
valid, and a model is trusted when 2 of its last 3 sittings were good. A new model,
and a model that comes back, start here. A route uses these after its quick
trusted tiers.

DEAD: every call is refused. A dead tier is kept, because free models often come
back, and it waits at the end of CHAIN, where no route uses it. A model goes here
only when its gateway does not list it any more AND a call was refused. A new model
that could not be tested yet waits here too.
"""

from __future__ import annotations

NOT_TRUSTED: dict[str, str] = {
    "Gemma 4 31B": "2026-11-17: good in 1 of 3 sittings, 36 to 66 s a call",
    "GLM-5.3 Flash (OrcaRouter)": "2026-11-16: 429 'free model capacity is limited'",
    "Gemini Helium": "2026-12-23: new",
    "DeepSeek V4.1 Flash 1214 (OrcaRouter)": "2026-12-23: new",
    "DeepSeek Flash (Bazaarlink)": "2026-12-23: new",
    "Beam Contributor (Bazaarlink)": "2026-12-23: new",
    "Glyph Cluster (Bazaarlink)": "2026-12-23: new",
    "Nemotron 3.5 Lightning (Bazaarlink)": "2026-12-23: new",
    "DeepSeek V4.1 Flash 1214 (LiteRouter)": "2026-12-23: back, 4 of 5 calls good",
    "GLM-5.3 cheap (LiteRouter)": "2026-12-23: back, 4 of 5 calls good",
    "DeepSeek V4 Flash 0731 (LiteRouter)": "2026-12-23: back, 4 of 5 calls good",
    "DeepSeek V4 Flash 0731 cheap (LiteRouter)": "2026-12-23: back, 5 of 5 calls good",
    "Qwen3.8 Max (LiteRouter)": "2026-12-23: back, 5 of 5 calls good",
    "Hy4 Flash (LiteRouter)": "2026-12-23: back, 5 of 5 calls good",
    "GLM-5.2 cheap (LiteRouter)": "2026-12-23: back, 5 of 5 calls good",
    "Qwen3.8 Flash (LiteRouter)": "2026-12-23: back, 5 of 5 calls good",
    "GLM-5.1 cheap (LiteRouter)": "2026-12-23: back, 5 of 5 calls good",
    "Qwen3 Coder (LiteRouter)": "2026-12-23: back, 5 of 5 calls good",
    "DeepSeek V3.1 (LiteRouter)": "2026-12-23: back, 5 of 5 calls good",
    "Mistral Large 3 (LiteRouter)": "2026-12-23: back, 5 of 5 calls good",
}

DEAD: dict[str, str] = {
    "GLM-5.3 Flash (Cline)": "2026-11-03: 402, it moved to the paid Cline Pass",
    "DeepSeek V4.1 Flash stable (LiteRouter)": "2026-11-02: not listed, 403",
    "DeepSeek V4 Pro (LiteRouter)": "2026-11-02: not listed, 403",
    "DeepSeek V4 Flash (Routeway)": "2026-11-02: 400 'No model found'",
    "GLM-5.2 (LiteRouter)": "2026-11-02: not listed, 403",
    "MiniMax M3 (LiteRouter)": "2026-11-02: not listed, 403",
    "MiniMax M3 cheap (LiteRouter)": "2026-11-02: not listed, 403",
    "GLM-5 (LiteRouter)": "2026-11-02: not listed, 403",
    "Kimi K2.6 cheap (LiteRouter)": "2026-11-02: not listed, 403",
    "GLM-5.1 (LiteRouter)": "2026-11-02: not listed, 403",
    "Kimi K2.7 Code cheap (LiteRouter)": "2026-11-02: not listed, 403",
    "Laguna S 2.1 (Cline)": "2026-11-02: not listed, 500 on every call",
    "Laguna S 2.1 (Kilo)": "2026-11-02: 404",
    "Qwen3.8 27B (Kilo)": "2026-11-02: 404",
    "Inkling Small (Kilo)": "2026-11-02: 404",
    "Step 3.7 Flash (Kilo)": "2026-11-02: 404",
    "Nemotron 3 Super (Kilo)": "2026-11-02: 404",
    "Nemotron 3 Super": "2026-11-02: 404 'unavailable for free'",
    "GLM-5.2 (Kilo)": "2026-09-28: 404 'the requested model does not exist'",
    "GLM-5.2": "2026-09-28: 404 'unavailable for free'",
    "DeepSeek V4 Flash (Kilo)": "2026-09-23: 404",
    "DeepSeek V4 Flash": "2026-09-23: 404 'unavailable for free'",
    # Mistral lists these two (Medium 3.5 and Small 4 under other names), but this
    # account gets 429 with a limit of 0 requests a minute on every call.
    "Mistral Medium": "2026-10-05: 429, limit 0 on this account",
    "Magistral Small": "2026-10-05: 429, limit 0 on this account",
    "Devstral 2": "2026-10-05: Mistral moved it to paid access",
    "Qwen3.8 Flash stable (LiteRouter)": "2026-11-15: not listed",
    "MiMo V2.6 Flash (LiteRouter)": "2026-11-15: not listed",
    "Beam 1.0 (Cline)": "2026-11-15: 402, it left the free list",
    "Ling 3.1 Flash (Kilo)": "2026-11-15: 404",
    "DeepSeek V4 Pro stable (LiteRouter)": "2026-11-20: not listed, 403",
    "DeepSeek V4 Flash 0731 stable (LiteRouter)": "2026-11-20: not listed, 403",
    "ERNIE 5.5 Flash Preview (Kilo)": "2026-12-23: not listed, 404",
    "North Mini Code (Kilo)": "2026-12-23: not listed, 404",
    "North Mini Code": "2026-12-23: not listed, 404",
    "Ling 3.1 Flash (Requesty)": "2026-12-23: not listed, 404",
    "Muse Glimmer 30B (Requesty)": "2026-12-23: not listed, 404",
    "Hy4 preview (OrcaRouter)": "2026-12-23: not listed, 404",
    "DeepSeek V4.1 Flash (OrcaRouter)": "2026-12-23: not listed, 404",
    "DeepSeek V4 Flash (OrcaRouter)": "2026-12-23: not listed, 404",
    "Hy3 (OrcaRouter)": "2026-12-23: not listed, 404",
    "MiniMax M3.1 Flash (Routeway)": "2026-12-23: not listed, 404",
    "Muse Glimmer 30B (Routeway)": "2026-12-23: not listed, 404",
    "DeepSeek V4 Flash 0731 (Bazaarlink)": "2026-12-23: not listed, 410",
    # New on 2026-12-23 and never tested. OpenRouter answered 429 twice for GLM-5.3; the
    # weekly job tests it again. Kimi K3.2 Flash was on LiteRouter's free list in the
    # afternoon and had left it in the evening.
    "GLM-5.3 (OpenRouter)": "2026-12-23: new, not tested yet",
    "Kimi K3.2 Flash (LiteRouter)": "2026-12-23: left the list before its test",
    "DeepSeek V4 Pro 0813 (LiteRouter)": "2026-12-23: not listed, a call was refused",
    "Hy3 (LiteRouter)": "2026-12-23: not listed, a call was refused",
}


def model_name(tier_name: str) -> str:
    """The name a line of this file uses: the tier name without its key number."""
    return tier_name.split(" (key ")[0]
