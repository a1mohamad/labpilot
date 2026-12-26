"""The calls a day that a provider allows for one model, as its list says (D241).

Only LiteRouter states it (2026-12-26): "limit": 100 for some of its free ids, and null
for those without a limit. The lists of the other 12 providers say nothing about it, so
their fixed numbers stay in write_ratings.py.

The last known number is kept in model_history.json under "daily": a model that leaves
the list for a day must not lose its number.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

# What "no limit" counts as. LiteRouter takes one call at a time, a call needs about
# 20 seconds and then the account rests for 8: more than about 3,000 a day do not fit.
NO_LIMIT = 3_000


def read(item: Mapping, field: str) -> int | None:
    """The calls a day of one model of a list. None: the list does not say it."""
    if not field or field not in item:
        return None
    value = item[field]
    if value is None:
        return NO_LIMIT
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return None  # another form than the one we know: better our own number
    return min(value, NO_LIMIT)


def key(provider: str, model_id: str) -> str:
    return f"{provider} {model_id}"


def stated(data: Mapping, provider: str, model_id: str) -> int | None:
    return data.get("daily", {}).get(key(provider, model_id))


def in_words(calls: int | None) -> str:
    if calls is None:
        return "our own number"
    return "no limit" if calls == NO_LIMIT else f"{calls:,}"


def remember(
    data: dict, reports: Iterable, ours: Iterable[tuple[str, str]]
) -> tuple[dict, dict[tuple[str, str], list[str]]]:
    """(`data` with the numbers of today, {(provider, "100 to no limit"): model ids}).

    `ours`: (provider, id) of every model that we use. A list that could not be read,
    and an id that is not listed today, change nothing."""
    facts = {r.provider: r.facts for r in reports}
    daily = dict(data.get("daily", {}))
    changed: dict[tuple[str, str], list[str]] = {}
    for provider, model_id in dict.fromkeys(ours):
        found = facts.get(provider, {}).get(model_id)
        if found is None or found.calls_a_day is None:
            continue
        name = key(provider, model_id)
        old, daily[name] = daily.get(name), found.calls_a_day
        if old != daily[name]:
            words = f"{in_words(old)} to {in_words(daily[name])}"
            changed.setdefault((provider, words), []).append(model_id)
    return {**data, "daily": daily}, changed
