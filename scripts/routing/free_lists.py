"""Read what every provider serves today and compare it with the chain.

    python -m scripts.routing.free_lists

Calls no model: the lists are metadata and cost no quota. For each provider:

    GONE     live models of ours that the provider does not list any more. Not dead
             yet: a call has to be refused too (weekly.py does that).
    BACK     dead models of ours that are listed again.
    NEW      ids that we do not use and that no rule of names.py skips.
    UNKNOWN  the list could not be read, or it came back empty. Nothing is known
             then, so nothing is GONE.

Gateways state their prices, so their list is a FREE list. Google, Mistral, Groq and
Cloudflare have a free allowance on normal models and state no free price: their list
only says that a model exists (`priced=False`). Cline has a public free list.
"""

from __future__ import annotations

import json
import os
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field

import requests

from labpilot.llm import registry as R
from scripts.routing._common import LOGS, load_env, today
from scripts.routing.calls import provider_key
from scripts.routing.names import why_skip

CONNECT, READ = 10.0, 20.0
ALL_LISTS = 75.0  # seconds for all of them; they are read at the same time


def _prices(pricing: dict):
    for key, value in pricing.items():
        if key.endswith("_per_million"):
            continue
        if isinstance(value, dict):
            yield from _prices(value)
        elif key != "unit":
            yield value


def costs_nothing(model: dict) -> bool:
    """Free means EVERY price it states is zero, and it states at least one."""
    pricing = model.get("pricing")
    prices = (
        list(_prices(pricing))
        if isinstance(pricing, dict)
        else [model.get("input_price"), model.get("output_price")]
    )
    prices.append(model.get("model_cost"))
    known = [p for p in prices if p not in (None, "")]
    try:
        return bool(known) and all(float(p) == 0 for p in known)
    except (TypeError, ValueError):
        return False


def _items(body) -> list[dict]:
    return body["data"] if isinstance(body, dict) else body


def free_ids(body) -> set[str]:
    """The ids of a gateway that states its prices."""
    ids = {str(m["id"]) for m in _items(body) if costs_nothing(m)}
    # LiteRouter marks its free ids with ":free"; its prices do not always say 0
    return ids | {str(m["id"]) for m in _items(body) if str(m["id"]).endswith(":free")}


def all_ids(body) -> set[str]:
    return {str(m["id"]) for m in _items(body)}


def google_ids(body) -> set[str]:
    return {
        m["name"].removeprefix("models/")
        for m in body["models"]
        if "generateContent" in m.get("supportedGenerationMethods", [])
    }


def cloudflare_ids(body) -> set[str]:
    return {m["name"] for m in body["result"]}


def cline_ids(body) -> set[str]:
    return {m["id"] for m in body["free"]}


@dataclass(frozen=True, slots=True)
class Source:
    provider: str  # the start of its key name, e.g. "GOOGLE"
    url: str
    read: Callable[[object], set[str]] = free_ids
    priced: bool = True
    header: str = "Authorization"
    needs: tuple[str, ...] = ()  # other variables that the url names


SOURCES = (
    Source("KILO", "https://api.kilo.ai/api/gateway/models"),
    Source("REQUESTY", "https://router.requesty.ai/v1/models"),
    Source("LITEROUTER", "https://api.literouter.com/v1/models"),
    Source("ORCAROUTER", "https://api.orcarouter.ai/v1/models"),
    Source("ROUTEWAY", "https://api.routeway.ai/v1/models"),
    Source("BAZAARLINK", "https://api.bazaarlink.ai/v1/models"),
    Source("TOKEN_HARBOR", "https://tokenharbor.ai/v1/models"),
    Source("OPENROUTER", "https://openrouter.ai/api/v1/models"),
    Source(
        "CLINE",
        "https://api.cline.bot/api/v1/ai/cline/recommended-models",
        read=cline_ids,
        header="",  # public: no key is sent
    ),
    Source(
        "GOOGLE",
        "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000",
        read=google_ids,
        priced=False,
        header="x-goog-api-key",
    ),
    Source("MISTRAL", "https://api.mistral.ai/v1/models", read=all_ids, priced=False),
    Source("GROQ", "https://api.groq.com/openai/v1/models", read=all_ids, priced=False),
    Source(
        "CLOUDFLARE",
        "https://api.cloudflare.com/client/v4/accounts/{CLOUDFLARE_ACCOUNT_ID}"
        "/ai/models/search?per_page=1000",
        read=cloudflare_ids,
        priced=False,
        needs=("CLOUDFLARE_ACCOUNT_ID",),
    ),
)


def read_list(source: Source) -> tuple[set[str] | None, str]:
    """(the ids, "") or (None, why): None is UNKNOWN and never an empty list."""
    headers = {}
    if source.header:
        key = os.environ.get(f"{source.provider}_API_KEY", "").strip()
        if not key:
            return None, f"{source.provider}_API_KEY is not set"
        bearer = source.header == "Authorization"
        headers[source.header] = f"Bearer {key}" if bearer else key
    values = {name: os.environ.get(name, "").strip() for name in source.needs}
    if not all(values.values()):
        return None, "its account number is not set"
    why = ""
    for attempt in range(2):  # once more, for a broken connection or a 5xx only
        if attempt:
            time.sleep(1.0)
        try:
            response = requests.get(
                source.url.format(**values), headers=headers, timeout=(CONNECT, READ)
            )
        except requests.RequestException as exc:
            why = f"no connection ({exc.__class__.__name__})"
            continue
        if response.status_code >= 500:
            why = f"HTTP {response.status_code}"
            continue
        if response.status_code != 200:
            return None, f"HTTP {response.status_code}"
        try:
            ids = source.read(response.json())
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            return None, f"the list has another shape ({exc.__class__.__name__})"
        return (ids, "") if ids else (None, "the list came back empty")
    return None, why


@dataclass(frozen=True, slots=True)
class Report:
    """One provider today. `ids` is None when its list could not be read."""

    provider: str
    ids: frozenset[str] | None
    why: str = ""
    priced: bool = True
    gone: tuple[str, ...] = ()  # tier names
    back: tuple[str, ...] = ()  # tier names
    new: tuple[str, ...] = ()  # provider ids
    skipped: dict[str, str] = field(default_factory=dict)  # id -> why


def compare(source: Source, ids: set[str] | None, why: str, chain, dead) -> Report:
    """Our tiers of one provider against its list."""
    if ids is None:
        return Report(source.provider, None, why, source.priced)
    # The other Google keys hold the same models, so key 1 stands for them.
    ours = [
        t
        for t in chain
        if provider_key(t) == source.provider and " (key " not in t.name
    ]
    used = {t.model for t in ours}
    new, skipped = [], {}
    for model_id in sorted(ids - used):
        reason = why_skip(model_id)
        if reason:
            skipped[model_id] = reason
        else:
            new.append(model_id)
    return Report(
        source.provider,
        frozenset(ids),
        "",
        source.priced,
        gone=tuple(t.name for t in ours if t.name not in dead and t.model not in ids),
        back=tuple(t.name for t in ours if t.name in dead and t.model in ids),
        new=tuple(new),
        skipped=skipped,
    )


def read_all(chain, dead, *, read=read_list, limit: float = ALL_LISTS) -> list[Report]:
    """Every provider at the same time. A list that is late is UNKNOWN."""
    found: dict[str, tuple[set[str] | None, str]] = {}

    def one(source: Source) -> None:
        try:
            found[source.provider] = read(source)
        except Exception as exc:  # one strange provider must not stop the others
            found[source.provider] = (None, exc.__class__.__name__)

    threads = [threading.Thread(target=one, args=(s,), daemon=True) for s in SOURCES]
    ends = time.monotonic() + limit
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(max(0.0, ends - time.monotonic()))
    late = (None, f"no answer in {limit:.0f} s")
    return [compare(s, *found.get(s.provider, late), chain, dead) for s in SOURCES]


def main() -> None:
    load_env()
    reports = read_all(R.CHAIN, R.KNOWN_DEAD)
    out = {}
    for r in reports:
        if r.ids is None:
            print(f"\n{r.provider}: UNKNOWN ({r.why})")
            out[r.provider] = {"unknown": r.why}
            continue
        kind = "free ids" if r.priced else "ids (no price stated)"
        print(f"\n{r.provider}: {len(r.ids)} {kind}, {len(r.skipped)} skipped")
        for label, names in (("GONE", r.gone), ("BACK", r.back), ("NEW", r.new)):
            if names:
                print(f"  {label}: " + ", ".join(names))
        out[r.provider] = {
            "ids": len(r.ids),
            "gone": r.gone,
            "back": r.back,
            "new": r.new,
            "skipped": r.skipped,
        }
    path = LOGS / f"free_lists_{today()}.json"
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"\nwritten: {path}")


if __name__ == "__main__":
    main()
