"""Which model is it? Hand-written rules: every provider writes names its own way.

"deepseek/deepseek-v4.1-flash-1214-free" on OrcaRouter and
"deepseek-v4.1-flash-1214:free" on LiteRouter are one model. Its FAMILY is
"DeepSeek V4.1 Flash": the name that ratings.py and accuracy.py use.

D120: a name that no rule here knows has no family; strength.py looks for a similar one.
strengths.jsonl beside this file holds the strengths that Artificial Analysis corrected,
one line for a family; they count only where the confidence here is "low".

To add a model by hand: a line in FAMILY (its tier name, family, strength) and a line in
IDS (its id at the providers). A test holds the two together for every such tier.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path

STRENGTHS = Path(__file__).with_name("strengths.jsonl")

# (start of the tier name, family, strength 1-5, confidence). The family is the name
# the bench used (accuracy.py). Strength: Artificial Analysis v5.0.1, older scores
# moved to that scale (section 31.19). The first line that fits wins.
FAMILY = [
    ("Gemini 3.5 Flash-Lite", "Gemini 3.5 Flash-Lite", 3, "high"),
    ("Gemini 3.1 Flash-Lite", "Gemini 3.1 Flash-Lite", 2, "medium"),
    ("Gemini 3.6 Flash", "Gemini 3.6 Flash", 4, "medium"),
    ("Gemini 3.8 Flash", "Gemini 3.8 Flash", 5, "high"),
    ("Gemini 4 Hydrogen", "Gemini 4 Hydrogen", 5, "high"),
    # 50 at the default effort, 55 at the highest (index v5.1, 2026-12-18)
    ("Gemini Helium", "Gemini Helium", 5, "high"),
    ("Gemma 4 26B A4B@", "Gemma 4 26B", 2, "medium"),
    ("Gemma 4 26B A4B", None, 2, "low"),  # Routeway finetunes: own family each
    ("Gemma 4 31B", "Gemma 4 31B", 1, "medium"),
    ("DeepSeek V4.1 Flash", "DeepSeek V4.1 Flash", 5, "high"),
    ("DeepSeek V4 Flash 0731", "DeepSeek V4 Flash 0731", 4, "low"),
    ("DeepSeek V4 Flash", "DeepSeek V4 Flash", 4, "medium"),
    ("DeepSeek V4 Pro", "DeepSeek V4 Pro", 4, "medium"),
    ("DeepSeek V3.2", "DeepSeek V3.2", 2, "low"),
    ("DeepSeek V3.1", "DeepSeek V3.1", 1, "low"),
    # Only Bazaarlink's: it says "v4-flash-0731 and v4.1-flash-1017, depending on
    # availability". Everywhere else "deepseek-flash" is the latest one (IDS).
    ("DeepSeek Flash (", "DeepSeek Flash", 4, "low"),
    ("GLM-5.4", "GLM-5.4", 5, "medium"),  # 42 at the highest effort, 36 at "high"
    ("GLM-5.3 Flash", "GLM-5.3 Flash", 4, "high"),
    ("GLM-5.3", "GLM-5.3", 5, "medium"),  # 32 on index v5, like V4.1 Flash 1017
    ("GLM-5.2", "GLM-5.2", 4, "low"),
    ("GLM-5.1", "GLM-5.1", 3, "low"),
    ("GLM-5", "GLM-5", 3, "low"),
    ("Kimi K3.1 Pro", "Kimi K3.1 Pro", 5, "medium"),  # 43 to 47; "-cheap" unproven
    ("Kimi K3 ", "Kimi K3", 5, "low"),  # only a score on an older index
    ("Mistral 5 Flash", "Mistral 5 Flash", 5, "high"),  # 40
    ("Mistral 5 Nano", "Mistral 5 Nano", 5, "medium"),  # 33 to 36
    ("Ergo 1.0", "Ergo 1.0", 5, "high"),  # 38
    ("Qwen4 35B A3B", "Qwen4 35B A3B", 4, "high"),  # 25
    ("Kimi K3.2 Flash", "Kimi K3.2 Flash", 4, "low"),  # no score found: a guess
    ("Kimi K2.7 Code", "Kimi K2.7 Code", 3, "low"),
    ("Kimi K2.6", "Kimi K2.6", 3, "low"),
    ("MiniMax M3.1 Flash", "MiniMax M3.1 Flash", 5, "high"),
    ("MiniMax M3", "MiniMax M3", 3, "low"),
    ("MiniMax M2.7", "MiniMax M2.7", 3, "low"),
    ("MiniMax M2.5", "MiniMax M2.5", 3, "low"),
    ("MiniMax M2 ", "MiniMax M2", 2, "low"),
    ("MiMo V2.6 Flash", "MiMo V2.6 Flash", 4, "high"),
    ("MiMo V2.5", "MiMo V2.5", 4, "low"),
    ("Hy4 Flash", "Hy4 Flash", 4, "low"),  # no score found: a guess
    ("Hy4", "Hy4", 5, "high"),
    ("Hy3", "Hy3", 3, "low"),
    ("Ling 3.1 Flash", "Ling 3.1 Flash", 5, "high"),
    ("Nemotron 3 Ultra", "Nemotron 3 Ultra", 3, "high"),
    ("Nemotron 3 Super", "Nemotron 3 Super", 2, "low"),
    ("Nemotron 3.5 Lightning", "Nemotron 3.5 Lightning", 2, "medium"),
    ("Nemotron 3.5 Super VL", "Nemotron 3.5 Super VL", 2, "low"),
    ("ERNIE 5.5 Flash Preview", "ERNIE 5.5 Flash Preview", 2, "low"),
    ("North Mini Code", "North Mini Code", 1, "medium"),
    ("Qwen3.8 Max", "Qwen3.8 Max", 4, "low"),  # no clear score found: a guess
    ("Qwen3.8 27B (Groq)", "Qwen3.8 27B Groq", 4, "high"),
    ("Qwen3.8 27B", "Qwen3.8 27B", 4, "high"),
    ("Qwen3.8 Flash", "Qwen3.8 Flash", 4, "low"),
    ("Qwen 3.7 Flash", "Qwen 3.7 Flash", 3, "low"),
    ("Qwen3 Coder Next", "Qwen3 Coder Next", 1, "low"),
    ("Qwen3 Coder", "Qwen3 Coder", 1, "low"),
    ("Qwen3 Next 80B", "Qwen3 Next 80B", 1, "low"),
    ("Mistral Large 3", "Mistral Large 3", 1, "low"),
    ("Mistral Medium", "Mistral Medium", 2, "low"),
    ("Magistral Small", "Magistral Small", 1, "low"),
    ("Devstral 2", "Devstral 2", 1, "low"),
    ("Mistral Nemo", "Ministral 8B", 1, "low"),  # it IS Ministral 8B (31.19)
    ("Ministral 8B", "Ministral 8B", 1, "low"),
    ("Ministral 14B", "Ministral 14B", 1, "low"),
    ("Codestral", "Codestral", 1, "low"),
    ("GPT-OSS 120B", "GPT-OSS 120B", 1, "high"),
    ("GPT-OSS 20B", "GPT-OSS 20B", 1, "low"),
    ("Muse Glimmer", "Muse Glimmer 30B", 2, "medium"),
    ("Laguna S 2.1", "Laguna S 2.1", 3, "low"),
    ("Inkling Small", "Inkling Small", 2, "low"),
    ("Step 3.7 Flash", "Step 3.7 Flash", 2, "low"),
    ("Beam", "Beam", 2, "low"),
    ("Glyph Cluster", "Glyph Cluster", 2, "low"),  # its maker is hidden: a guess
    # Old models that some provider still lists. Not in the chain: they stand here so
    # that the weekly job sees that they are weak (D196).
    ("Llama 3.3 70B", "Llama 3.3 70B", 1, "low"),
    ("Llama 4 Scout", "Llama 4 Scout", 1, "low"),
    ("Qwen3 32B", "Qwen3 32B", 1, "low"),
    ("Qwen2.5 Coder 32B", "Qwen2.5 Coder 32B", 1, "low"),
    ("Granite 4.0", "Granite 4.0", 1, "low"),
    ("Mistral Small 3.1", "Mistral Small 3.1", 1, "low"),
    ("GLM-4.7 Flash", "GLM-4.7 Flash", 2, "low"),
]


def load_strengths(path: Path = STRENGTHS) -> dict[str, dict]:
    """family -> its line of strengths.jsonl."""
    if not path.exists():
        return {}
    lines = path.read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines if line.strip()]
    return {row["family"]: row for row in rows}


def _corrected(corrected: Mapping[str, int] | None) -> Mapping[str, int]:
    if corrected is not None:
        return corrected
    return {family: row["strength"] for family, row in load_strengths().items()}


def family_of(
    name: str, corrected: Mapping[str, int] | None = None
) -> tuple[str, int, str] | None:
    """(family, strength, confidence) of a tier name, or None when no line fits.

    `corrected`: the strengths of strengths.jsonl; None reads the file."""
    if name.split(" (key")[0] == "Gemma 4 26B A4B":
        name = "Gemma 4 26B A4B@"
    for start, family, strength, confidence in FAMILY:
        if name.startswith(start):
            if family is None:  # a Routeway Gemma finetune
                family = "Gemma 26B " + name.split("A4B ")[1].split(" (")[0]
            if confidence == "low" and family in _corrected(corrected):
                return family, _corrected(corrected)[family], "medium"
            return family, strength, confidence
    return None


def strength_of_family(
    family: str, corrected: Mapping[str, int] | None = None
) -> tuple[int, str]:
    """(strength, confidence) of a family that a rule below gave."""
    if family.startswith("Gemma 26B "):
        family = family.replace("Gemma 26B", "Gemma 4 26B A4B") + " (Routeway)"
    exact = [line for line in FAMILY if line[0].strip() == family]
    first = [line for line in FAMILY if line[1] == family]
    if exact or first:
        family = (exact or first)[0][0]
    found = family_of(family, corrected)
    if found is None:
        raise KeyError(f"{family!r} has an id but no line in FAMILY")
    return found[1:]


# (the whole cleaned id, family). A build with a date is found without its date too.
IDS = [
    (r"gemini-3\.5-flash-lite", "Gemini 3.5 Flash-Lite"),
    (r"gemini-3\.1-flash-lite", "Gemini 3.1 Flash-Lite"),
    (r"gemini-3\.6-flash", "Gemini 3.6 Flash"),
    (r"gemini-3\.8-flash", "Gemini 3.8 Flash"),
    (r"gemini-4-hydrogen", "Gemini 4 Hydrogen"),
    (r"gemini-helium", "Gemini Helium"),
    (r"gemma-4-26b-a4b-it", "Gemma 4 26B"),
    (r"gemma-4-31b-it", "Gemma 4 31B"),
    (r"deepseek-v4\.1-flash", "DeepSeek V4.1 Flash"),
    (r"deepseek-v4-flash-0731", "DeepSeek V4 Flash 0731"),
    (r"deepseek-v4-flash", "DeepSeek V4 Flash"),
    (r"deepseek-v4-pro", "DeepSeek V4 Pro"),
    (r"deepseek-v3\.2", "DeepSeek V3.2"),
    (r"deepseek-v3\.1", "DeepSeek V3.1"),
    # DeepSeek's own name for its latest model: "simply use deepseek-flash to access the
    # latest model", V4.1 Flash 1214 (api-docs.deepseek.com/updates, 2026-12-14).
    (r"deepseek-flash", "DeepSeek V4.1 Flash"),
    (r"glm-5\.3-flash", "GLM-5.3 Flash"),
    (r"glm-5\.3", "GLM-5.3"),
    (r"glm-5\.2", "GLM-5.2"),
    (r"glm-5\.1", "GLM-5.1"),
    (r"glm-5", "GLM-5"),
    (r"glm-5\.4", "GLM-5.4"),
    (r"kimi-k3\.1-pro", "Kimi K3.1 Pro"),
    (r"kimi-k3", "Kimi K3"),
    (r"mistral-5-flash", "Mistral 5 Flash"),
    (r"mistral-5-nano", "Mistral 5 Nano"),
    (r"ergo-1\.0", "Ergo 1.0"),
    (r"qwen4-35b-a3b", "Qwen4 35B A3B"),
    (r"kimi-k3\.2-flash", "Kimi K3.2 Flash"),
    (r"kimi-k2\.7-code", "Kimi K2.7 Code"),
    (r"kimi-k2\.6", "Kimi K2.6"),
    (r"minimax-m3\.1-flash", "MiniMax M3.1 Flash"),
    (r"minimax-m3", "MiniMax M3"),
    (r"minimax-m2\.7", "MiniMax M2.7"),
    (r"minimax-m2\.5", "MiniMax M2.5"),
    (r"minimax-m2", "MiniMax M2"),
    (r"mimo-v2\.6-flash", "MiMo V2.6 Flash"),
    (r"mimo-v2\.5", "MiMo V2.5"),
    (r"hy4-flash", "Hy4 Flash"),
    (r"hy4(-preview)?", "Hy4"),
    (r"hy3", "Hy3"),
    (r"ling-3\.1-flash", "Ling 3.1 Flash"),
    (r"nemotron-3-ultra(-550b-a55b)?", "Nemotron 3 Ultra"),
    (r"nemotron-3-super(-120b-a12b)?", "Nemotron 3 Super"),
    (r"nemotron-3\.5-lightning(-30b-a3b)?", "Nemotron 3.5 Lightning"),
    (r"nemotron-3\.5-super-vl", "Nemotron 3.5 Super VL"),
    (r"ernie-5\.5-flash-preview", "ERNIE 5.5 Flash Preview"),
    (r"north-mini-code", "North Mini Code"),
    (r"qwen3\.8-max", "Qwen3.8 Max"),
    (r"qwen3\.8-27b", "Qwen3.8 27B"),
    (r"qwen3\.8-flash", "Qwen3.8 Flash"),
    (r"qwen3\.7-flash", "Qwen 3.7 Flash"),
    (r"qwen3-coder-next", "Qwen3 Coder Next"),
    (r"qwen3-coder", "Qwen3 Coder"),
    (r"qwen3-next-80b-a3b-instruct", "Qwen3 Next 80B"),
    (r"mistral-large-3", "Mistral Large 3"),
    (r"mistral-medium", "Mistral Medium"),
    (r"magistral-small", "Magistral Small"),
    (r"devstral", "Devstral 2"),
    (r"open-mistral-nemo", "Ministral 8B"),
    (r"ministral-(3-)?8b(-instruct)?", "Ministral 8B"),
    (r"ministral-(3-)?14b(-instruct)?", "Ministral 14B"),
    (r"codestral", "Codestral"),
    (r"gpt-oss-120b", "GPT-OSS 120B"),
    (r"gpt-oss-20b", "GPT-OSS 20B"),
    (r"muse-glimmer-30b", "Muse Glimmer 30B"),
    (r"laguna-s-2\.1", "Laguna S 2.1"),
    (r"inkling-small", "Inkling Small"),
    (r"step-3\.7-flash", "Step 3.7 Flash"),
    (r"beam(-contributor)?", "Beam"),
    (r"glyph-cluster", "Glyph Cluster"),
    (r"llama-3\.3-70b", "Llama 3.3 70B"),
    (r"llama-3\.3-70b-instruct(-fp8-fast)?", "Llama 3.3 70B"),
    (r"llama-4-scout(-17b-16e-instruct)?", "Llama 4 Scout"),
    (r"qwen3-32b", "Qwen3 32B"),
    (r"qwen3-coder-30b-a3b-instruct", "Qwen3 Coder"),
    (r"qwen2\.5-coder-32b(-instruct)?", "Qwen2.5 Coder 32B"),
    (r"granite-4\.0-h-micro", "Granite 4.0"),
    (r"mistral-small-3\.1-24b(-instruct)?", "Mistral Small 3.1"),
    (r"glm-4\.7-flash", "GLM-4.7 Flash"),
]


def known_ids() -> list[tuple[str, str]]:
    """(a plain id, its family) for every rule above, to look for similar models."""
    plain = [(re.sub(r"\([^)]*\)\?", "", rule), family) for rule, family in IDS]
    return [(rule.replace("\\.", "."), family) for rule, family in plain]


_FINETUNE = re.compile(
    r"gemma-4-26b-a4b-it-(darksoul|moonlight|musica|luminous|chimerax|meromero)"
)
_FINETUNE_NAMES = {"meromero": "MeroMero"}
# Ids whose meaning is hidden in a part that clean() takes away.
_WHOLE_IDS = {"deepseek-flash-free": "DeepSeek Flash"}  # Bazaarlink


def clean(model_id: str) -> str:
    """The id without what a provider adds: its own prefix, ":free", "-cheap"..."""
    text = model_id.lower().rsplit("/", 1)[-1].removesuffix(":free")
    text = re.sub(r"(?<=\d)free$", "", text)  # Bazaarlink writes "0731free"
    while True:
        shorter = re.sub(r"-(free|cheap|stable|latest|thinking)$", "", text)
        if shorter == text:
            return text
        text = shorter


def plain(model_id: str) -> str:
    """ "z-ai/glm-5.5:free" and "glm-5.5" are one offer of one provider."""
    return model_id.lower().rsplit("/", 1)[-1].removesuffix(":free")


def dotted(name: str) -> str:
    """ "solar-mini-4-5" is "solar-mini-4.5": some providers write no dot."""
    return re.sub(r"(?<=-\d)-(\d)(?=-|$)", r".\1", name)


def without_date(name: str) -> str:
    """ "deepseek-v4.1-flash-1214" is a build of deepseek-v4.1-flash."""
    return re.sub(r"-(\d{4}|\d{6}|\d{8})$", "", name)


def family_of_id(model_id: str) -> str | None:
    """The family of a provider's id, or None: then a person has to look at it."""
    whole = model_id.lower().rsplit("/", 1)[-1].removesuffix(":free")
    if whole in _WHOLE_IDS:
        return _WHOLE_IDS[whole]
    name = clean(model_id)
    finetune = _FINETUNE.fullmatch(name)
    if finetune:
        word = finetune[1]
        return "Gemma 26B " + _FINETUNE_NAMES.get(word, word.capitalize())
    for text in (name, without_date(name)):
        for pattern, family in IDS:
            if re.fullmatch(pattern, text):
                return family
    return None


# A decision model writes no text; decision_check.py has its own list of them. (Jev
# Router is not one: it chooses a chat model.)
DECISION = re.compile(r"decision|decider|(^|/)(clef|jev)(?!-router)\b")
# New ids that nobody has to look at, and why.
SKIP = [
    (DECISION.pattern, "a decision model"),
    (r"(^|/)clairic", "it takes values out of a text, it does not chat"),
    (
        r"embed|rerank|bge-|moderation|guard|safety|classif|sst-2|resnet",
        "not a chat model",
    ),
    (
        r"tts|speech|voice|voxtral|whisper|transcri|audio|aura|nova-|orpheus|lyria|"
        r"turn-|phonellm|melo",
        "sound",
    ),
    (
        r"image|flux|banana|diffusion|dreamshaper|lucid|phoenix|vision|video|ocr|"
        r"moondream|-vl\b|omni|llava",
        "pictures or video",
    ),
    (
        r"robotics|computer-use|deep-research|antigravity|toolcall|translat|"
        r"indictrans|m2m100|vibe-cli|-fim|allam|sea-lion|eurollm|customtools",
        "made for another job",
    ),
    (r"^auto(:free)?$|/free$|-auto/|^~|-latest$", "it chooses the model itself"),
    # "-thinking" is not here: free_lists.py skips it only beside its normal version.
    (r"abliterated|uncensored|unrestricted|-lora", "a changed copy of another model"),
    # Read 2026-12-24 from real calls: 403 "not available on the Workers Free plan".
    (
        r"^@cf/(deepseek-ai/deepseek-v4\.1-flash-|zai-org/glm-5\.3$|"
        r"thinkingmachines/inkling-2-small$)",
        "Cloudflare serves it on the paid plan only",
    ),
    (r"^(models/)?gemini-(2|3-|3\.1-pro)", "an older Gemini"),
    (r"^(models/)?gemini-3\.(5|7)-flash$", "Google sends it to a newer Flash"),
    # Read 2026-12-24 from 5 real calls: "served by gemini-helium".
    (r"^(models/)?gemini-4-helium$", "another name of Gemini Helium"),
    (r"^(models/)?gemini-4-(argon|carbon|neon)$", "limit 0 on our free accounts"),
]
# Billions of parameters. Only a stated size counts, never a word like "nano" or "mini":
# Mistral 5 Nano has 95 billion and was skipped for its name on 2026-12-23.
SMALLEST = 13


def normal_ids(model_id: str) -> set[str]:
    """The ids that the normal version of a "-thinking" id can have, or nothing.

    "x-thinking-cheap:free" -> "x-cheap:free" and "x:free". We send every model the wish
    to think, so both do the same (measured 2026-12-24 on DeepSeek V4.1 Flash 1214: 149
    to 168 thinking tokens with either id)."""
    if "-thinking" not in model_id.lower():
        return set()
    normal = re.sub(r"-thinking", "", model_id, flags=re.IGNORECASE)
    return {normal, re.sub(r"-(cheap|stable)(?=:|$)", "", normal)}


def why_skip(model_id: str) -> str | None:
    """Why this new id needs no person, or None."""
    text = model_id.lower()
    for pattern, reason in SKIP:
        if re.search(pattern, text):
            return reason
    # "qwen4-35b-a3b" has 35 billion; the "a3b" is only the part that is active.
    sizes = [float(n) for n in re.findall(r"(?<![a-z\d.])(\d+(?:\.\d+)?)b\b", text)]
    if sizes and max(sizes) < SMALLEST:
        return "too small"
    return None
