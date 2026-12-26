"""Propose labpilot/llm/ratings.py from the registry and the last sittings.

    python -m scripts.routing.write_ratings           write proposed/ratings.py
    python -m scripts.routing.write_ratings --apply   ... and put it in labpilot/llm/

Calls no model. One row per tier of the chain (Google key 1 stands for the other
keys): its family, its strength 1-5 (names.py), its seconds, its calls a day and a
penalty. A dead tier has a row too, so a model comes back by moving ONE line in
registry/state.py.

The present ratings.py is the memory. A speed moves only when the sittings
(model_history.json) hold at least 3 good calls and say something clearly different
(CLEARLY): one slow evening must not change a route. per_day comes from
the list of the provider where it states it (daily_limits.py); else it follows, like the
penalties, the measured limits of each provider (sections 31.18 and 31.19).
"""

from __future__ import annotations

import shutil
import statistics
import subprocess
import sys
from collections.abc import Iterable, Mapping
from dataclasses import replace

from labpilot.llm import registry as R
from labpilot.llm.ratings import ALL, Rating
from labpilot.llm.registry.added import ADDED, AddedModel
from scripts.routing import daily_limits, history
from scripts.routing._common import LLM, PROPOSED
from scripts.routing.names import family_of
from scripts.routing.speed_check import is_scarce

PROVIDERS = (
    "GOOGLE",
    "LITEROUTER",
    "TOKEN_HARBOR",
    "KILO",
    "REQUESTY",
    "ORCAROUTER",
    "ROUTEWAY",
    "BAZAARLINK",
    "CLINE",
    "OPENROUTER",
    "GROQ",
    "CLOUDFLARE",
    "MISTRAL",
)


def provider_of(t):
    return next(p.lower() for p in PROVIDERS if t.api_key_env.startswith(p))


def per_day(p, t, data: Mapping | None = None):
    """Calls a day of the POOL: what the list of the provider states (D241), else our
    own number (31.18 B, 31.19 table 2)."""
    said = daily_limits.stated(data or {}, p.upper(), t.model)
    if said is not None:
        return said
    name = t.name
    if p == "google":
        return 20 if is_scarce(t) else 14_400 if "Gemma" in name else 500
    return {
        "literouter": 100,
        "token_harbor": 130,
        "kilo": 1000,
        "requesty": 200,
        "orcarouter": 250 if "Hy4" in name else 50,
        "routeway": 200,
        "bazaarlink": 60,
        "cline": 100,
        "openrouter": 50,
        "groq": 100 if "Qwen" in name else 1000,  # its own reply, 2026-12-23
        "cloudflare": 40,
        "mistral": 1000,
    }[p]


def penalty(p, t, valid):
    x = 1 - valid
    if getattr(t, "max_concurrent", None) == 1:
        x += 0.1
    rpm = getattr(t, "requests_per_minute", None)
    if rpm is not None:
        x += 0.3 if rpm <= 2 else 0.2 if rpm <= 5 else 0.05 if rpm <= 10 else 0.0
    if p in ("kilo", "openrouter", "bazaarlink"):
        x += 0.1  # a pool shared with other users
    if p == "cline":
        x += 0.1  # the quota is published nowhere
    if p == "cloudflare":
        x += 0.15  # neurons: a long prompt costs a large part of the day
    return round(min(1.0, x), 2)


NEVER_MEASURED = (30.0, 30.0, 0.3)
CLEARLY = 1.5  # times slower or faster, and by more than a second


def moved(old: float, new: float | None) -> float:
    """The new speed when it is clearly another one, else the old one."""
    if new is None or abs(new - old) <= 1.0 or old / CLEARLY <= new <= old * CLEARLY:
        return old
    return new


def measured(data: dict, name: str, old: Rating | None) -> tuple[float, float, float]:
    """(seconds, big seconds, valid share) of a tier."""
    now = (old.seconds, old.big_seconds, old.valid) if old else NEVER_MEASURED
    if now == NEVER_MEASURED:  # nothing to protect: any call is better than nothing
        new = history.speed(data, name, enough=1)
        if new.seconds is None:
            return now
        return new.seconds, new.big_seconds or new.seconds, new.valid
    new = history.speed(data, name)
    small, big, valid = now
    if new.valid is not None and abs(new.valid - valid) >= 0.2:
        valid = new.valid
    return moved(small, new.seconds), moved(big, new.big_seconds), valid


def not_too_quick(
    table: dict[str, Rating], new: set[str], dead: set[str]
) -> dict[str, Rating]:
    """A new id of a known model starts with the usual speed of this model there (D243).

    One weekly test asks five short questions. In its first one deepseek-flash looked
    quicker than its sister ids, so it led the answer; on 21 real answers it needed 1.34
    times as long as the sister it had passed (M125). `new`: too few tests until now."""
    out = dict(table)
    for name in new & table.keys():
        row = table[name]
        sisters = [
            other
            for n, other in table.items()
            if n not in new
            and n not in dead
            and (other.family, other.provider) == (row.family, row.provider)
            and (other.seconds, other.big_seconds, other.valid) != NEVER_MEASURED
        ]
        if sisters:
            small = statistics.median(r.seconds for r in sisters)
            big = statistics.median(r.big_seconds for r in sisters)
            out[name] = replace(
                row,
                seconds=round(max(row.seconds, small), 1),
                big_seconds=round(max(row.big_seconds, big), 1),
            )
    return out


def rows(
    chain,
    dead,
    data: dict,
    old: dict[str, Rating],
    *,
    added: Iterable[AddedModel] = ADDED,
    corrected: Mapping[str, int] | None = None,
) -> dict[str, Rating]:
    """One rating for each tier, in chain order, without the other Google keys. An added
    model has its family and strength in its own line, the others in names.py."""
    lines = {m.name: (m.family, m.strength, m.confidence) for m in added}
    live_in_pool: dict[str, int] = {}
    for t in chain:
        if t.name not in dead:
            live_in_pool[t.pool] = live_in_pool.get(t.pool, 0) + 1
    out = {}
    for t in chain:
        if " (key " in t.name:
            continue
        found = lines.get(t.name) or family_of(t.name, corrected)
        if found is None:
            raise SystemExit(
                f"{t.name!r} has no family. Add a line to FAMILY in names.py: "
                "(start of the tier name, family, strength 1-5, confidence)."
            )
        family, strength, confidence = found
        small, big, valid = measured(data, t.name, old.get(t.name))
        p = provider_of(t)
        sharing = live_in_pool.get(t.pool, 0) + (t.name in dead)
        day = per_day(p, t, data)
        out[t.name] = Rating(
            family,
            p,
            strength,
            confidence,
            round(small, 1),
            round(big, 1),
            round(valid, 2),
            round(day / sharing),
            day <= 20,
            penalty(p, t, valid),
        )
    new = {n for n in lines if history.tests(data, n) < history.RECENT}
    return not_too_quick(out, new, set(dead))


HEAD = '''"""One row per tier: what the routes need to know about it (section 33).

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
'''
FOOT = """}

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
"""


def as_text(table: dict[str, Rating]) -> str:
    lines = []
    # By provider and name, so that a new order of the chain moves no line here.
    for name, r in sorted(table.items(), key=lambda x: (x[1].provider, x[0])):
        values = (
            r.family,
            r.provider,
            r.strength,
            r.confidence,
            r.seconds,
            r.big_seconds,
            r.valid,
            r.per_day,
            r.scarce,
            r.penalty,
        )
        lines.append(f"    {name!r}: Rating({', '.join(map(repr, values))}),")
    return HEAD + "\n".join(lines) + "\n" + FOOT


def write(target, table: dict[str, Rating]) -> None:
    target.write_text(as_text(table), encoding="utf-8", newline="\n")
    # The ruff of this Python: a virtual environment that is not active has no "ruff".
    command = [sys.executable, "-m", "ruff", "format", "--quiet", str(target)]
    subprocess.run(command, check=False, timeout=60)


def main():
    table = rows(R.CHAIN, set(R.KNOWN_DEAD), history.load(), ALL)
    target = PROPOSED / "ratings.py"
    write(target, table)
    print(f"{len(table)} rows proposed: {target}")
    if "--apply" in sys.argv:
        shutil.copy2(target, LLM / "ratings.py")
        print(f"applied: {LLM / 'ratings.py'}  (review the diff, then run the tests)")


if __name__ == "__main__":
    main()
