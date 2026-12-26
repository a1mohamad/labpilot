"""A small chain and small lists, so that no test here needs the real registry."""

from __future__ import annotations

from labpilot.llm.openai_compatible import OpenAICompatibleProvider
from scripts.routing.calls import OK, Result
from scripts.routing.free_lists import Facts, Listing, Report


def tier(name: str, *, key: str = "KILO_API_KEY", model: str = "", **kwargs):
    return OpenAICompatibleProvider(
        name=name,
        tier=0,
        url="https://example.invalid/v1",
        model=model or name.lower().replace(" ", "-"),
        api_key_env=key,
        context_window=100_000,
        max_output_tokens=8_000,
        **kwargs,
    )


def result(name: str, kind: str = OK, size: str = "100", why: str = "") -> Result:
    return Result(name, size, kind, 2.0, why)


def report(provider: str = "KILO", ids=("x",), **kwargs) -> Report:
    return Report(provider, None if ids is None else frozenset(ids), **kwargs)


def empty() -> dict:
    return {"sittings": {}, "seen": {}, "offered": {}, "refused": [], "daily": {}}


def listing(*ids: str, decisions=()) -> Listing:
    """A list of a provider that states only ids."""
    return Listing(frozenset(ids), {i: Facts() for i in ids}, frozenset(decisions))
