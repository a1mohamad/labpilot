"""The models that the weekly job added by itself: one LINE of a file for each.

`added_models.jsonl` holds one JSON object a line (D195). To refuse a model, delete
its line: nothing else names it, also not when it is the last one. The job remembers
that and never adds it again (scripts/routing/refused_models.txt).

The tiers are built here with the functions of each gateway, so a line cannot forget a
shared quota, "one call at a time" or a header. Its place in CHAIN follows from its
strength (order.py). A text of a provider is never written into Python code: it stays
data, and only an id made of normal characters is accepted.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

from labpilot.llm.openai_compatible import OpenAICompatibleProvider
from labpilot.llm.registry._shared import OPENROUTER_REASONING
from labpilot.llm.registry.cline import _cline
from labpilot.llm.registry.cloudflare import CLOUDFLARE_URL
from labpilot.llm.registry.google import SLOW_START_SECONDS, _gemini, _other_accounts
from labpilot.llm.registry.groq import GROQ_URL
from labpilot.llm.registry.kilo import _kilo
from labpilot.llm.registry.literouter import _literouter
from labpilot.llm.registry.mistral import _mistral_small
from labpilot.llm.registry.openrouter import OPENROUTER_URL
from labpilot.llm.registry.orcarouter import _orcarouter
from labpilot.llm.registry.requesty import _requesty
from labpilot.llm.registry.routeway import ROUTEWAY_DEEPSEEK_TIMEOUT, _routeway
from labpilot.llm.registry.token_harbor import _token_harbor

FILE = Path(__file__).with_name("added_models.jsonl")

# The provider as its key name says it -> the word in the name of a tier.
SHOWN = {
    "KILO": "Kilo",
    "REQUESTY": "Requesty",
    "LITEROUTER": "LiteRouter",
    "ORCAROUTER": "OrcaRouter",
    "ROUTEWAY": "Routeway",
    "TOKEN_HARBOR": "Token Harbor",
    "OPENROUTER": "OpenRouter",
    "CLINE": "Cline",
    "GOOGLE": "Google",
    "MISTRAL": "Mistral",
    "GROQ": "Groq",
    "CLOUDFLARE": "Cloudflare",
}
_ID = re.compile(r"[A-Za-z0-9@][\w.:/+@-]{0,119}")


@dataclass(frozen=True, slots=True)
class AddedModel:
    provider: str
    model: str  # the id that the provider wants
    family: str  # the name that ratings.py and accuracy.py use
    strength: int
    confidence: str  # high, medium or low
    strength_from: str  # where the strength comes from, in a few words
    context_window: int
    max_output_tokens: int
    limits: str  # where they come from: stated, stated for the same model, safe guess
    added: str  # the day

    @property
    def name(self) -> str:
        return name_of(self.provider, self.model)

    def problem(self) -> str | None:
        """Why this line cannot be used, or None."""
        if self.provider not in SHOWN:
            return f"no gateway function for {self.provider!r}"
        if not is_normal_id(self.model):
            return "its id holds strange characters"
        if self.strength not in (1, 2, 3, 4, 5):
            return f"strength {self.strength!r} is not 1 to 5"
        for size in (self.context_window, self.max_output_tokens):
            if not isinstance(size, int) or size <= 0:
                return f"{size!r} is not a limit"
        if self.max_output_tokens > self.context_window:
            return "it writes more than its window holds"
        return None


def is_normal_id(model_id: str) -> bool:
    """No "//": an id must not be a link, because it stands in a public pull request."""
    return bool(_ID.fullmatch(model_id)) and "//" not in model_id


def name_of(provider: str, model_id: str) -> str:
    """The name of its tier: the id as it is, so two models never share a name."""
    return f"{model_id} ({SHOWN[provider]})"


def is_added_name(tier_name: str) -> bool:
    """Does this name come from here? A line in state.py may be older than a deletion
    of its model. A name written by hand holds a capital or a space before the "(", and
    never a "/" ("@cf/x/Zeta-9-32B" is an id). For the models of today ask ADDED."""
    start, _, end = tier_name.rpartition(" (")
    return (
        end.removesuffix(")") in SHOWN.values()
        and (start == start.lower() or "/" in start)
        and is_normal_id(start)
    )


def read(text: str) -> tuple[AddedModel, ...]:
    """The models of the file. A broken line is an error that names the line."""
    models = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            model = AddedModel(**json.loads(line))
            problem = model.problem()
        except (TypeError, ValueError) as exc:
            problem = str(exc)
        if problem:
            raise ValueError(f"{FILE.name}, line {number}: {problem}")
        models.append(model)
    return tuple(models)


def load(path: Path = FILE) -> tuple[AddedModel, ...]:
    """No file means no added model: deleting the last line may delete it too."""
    return read(path.read_text(encoding="utf-8")) if path.exists() else ()


def as_text(models: Iterable[AddedModel]) -> str:
    return "".join(json.dumps(asdict(m), ensure_ascii=True) + "\n" for m in models)


# --------------------------------------------------------------------- the tiers


def _google(name: str, model: str, context_window: int, max_output_tokens: int):
    """Like Helium: no thinking level is sent, and it may start slowly. How many calls
    a day it gives is not known, so the routes count 20 (write_ratings.py)."""
    return _gemini(
        name=name,
        model=model,
        context_window=context_window,
        max_output_tokens=max_output_tokens,
        thinking=None,
        first_piece_seconds=SLOW_START_SECONDS,
    )


def _plain(url: str, key: str, **more) -> Callable:
    """The gateways that have no function of their own: one pool for the account. No
    reasoning field, because each of their models takes other words for it."""

    def build(**kwargs) -> OpenAICompatibleProvider:
        return OpenAICompatibleProvider(
            tier=0, url=url, api_key_env=key, **more, **kwargs
        )

    return build


def _without_output(build: Callable, **more) -> Callable:
    """A gateway whose own function sets the output cap."""

    def built(*, max_output_tokens: int, **kwargs):
        return build(**kwargs, **more)

    return built


BUILD: dict[str, Callable] = {
    "KILO": _kilo,
    "REQUESTY": _requesty,
    "LITEROUTER": _literouter,
    "ORCAROUTER": _orcarouter,
    "ROUTEWAY": _without_output(_routeway, timeout=ROUTEWAY_DEEPSEEK_TIMEOUT),
    "TOKEN_HARBOR": _without_output(_token_harbor),
    "OPENROUTER": _plain(
        OPENROUTER_URL, "OPENROUTER_API_KEY", extra_body=OPENROUTER_REASONING
    ),
    "CLINE": _cline,
    "GOOGLE": _google,
    "MISTRAL": _without_output(_mistral_small),
    "GROQ": _plain(GROQ_URL, "GROQ_API_KEY"),
    "CLOUDFLARE": _plain(
        CLOUDFLARE_URL,
        "CLOUDFLARE_API_KEY",
        account_env="CLOUDFLARE_ACCOUNT_ID",
        stream_usage=False,
    ),
}


def tiers_of(model: AddedModel) -> tuple:
    """Its tier, and for Google the same model on every other key."""
    tier = BUILD[model.provider](
        name=model.name,
        model=model.model,
        context_window=model.context_window,
        max_output_tokens=model.max_output_tokens,
    )
    return (tier, *_other_accounts(tier)) if model.provider == "GOOGLE" else (tier,)


ADDED = load()
