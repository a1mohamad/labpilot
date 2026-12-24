"""Availability, speed and trust of the live tiers: one sitting (section 31.19).

    python -m scripts.routing.speed_check --quick            one short call each
    python -m scripts.routing.speed_check                    five calls each
    python -m scripts.routing.speed_check --only "DeepSeek" --providers literouter
    python -m scripts.routing.speed_check --dead --only "Hy3 (LiteRouter)"
    python -m scripts.routing.speed_check --dry-run          print the plan only

SPENDS REAL QUOTA. Every call sends real code between two random codes, so a cache
cannot answer. Sizes: 100, 200, 500, 4,000 and 20,000 tokens. The calls of a Google
model go to our keys in turn. The models with about 20 calls a day (SCARCE) are asked
only when --only names them.

NO CALL CAN BLOCK IT: the limits are in calls.py (60 s for a short call, 120 s for a
long one, 50 minutes for all). One retry, only for a broken
connection or a 5xx. Three failures in a row stop a provider; the rest is UNKNOWN.

Each call is written at once to artifacts/routing-bench/logs/speed_<date>.jsonl, and
a second run on the same day does not repeat it (--again starts a new sitting). The
end of the run adds the sitting to model_history.json, which write_ratings.py reads
(--no-save leaves it alone).
"""

from __future__ import annotations

import argparse
import threading
import time
from datetime import date

from labpilot.llm import registry as R
from scripts.routing import history
from scripts.routing._common import (
    LOGS,
    append,
    check_network,
    load_env,
    read_jsonl,
    today,
)
from scripts.routing.calls import (
    ACCOUNT,
    BROKEN,
    FULL,
    QUICK,
    UNKNOWN,
    Job,
    Result,
    Run,
    lane_key,
    on_every_key,
)

# About 20 calls a day for each key. The weekly job gives each of them five calls on
# five different keys (D192).
SCARCE = ("gemini-3.6-flash", "gemini-3.8-flash", "gemini-4-hydrogen", "gemini-helium")


# The Google models that give more. Every OTHER Google model counts as one with 20 calls
# a day, also a new one that nobody has measured (D195).
PLENTY = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemma-4-26b-a4b-it",
    "gemma-4-31b-it",
)


def is_scarce(tier) -> bool:
    return tier.api_key_env.startswith("GOOGLE") and tier.model not in PLENTY


def log_of(day: str):
    return LOGS / f"speed_{day}.jsonl"


class Log:
    """Every result, written the moment it is known, and what is known already."""

    def __init__(self, path, *, again: bool = False) -> None:
        self.path = path
        self._lock = threading.Lock()
        self._known: dict[tuple[str, str], Result] = {}
        for row in [] if again else read_jsonl(path):
            # Asked again: a broken connection said nothing about the model, and a
            # person may have repaired the account since then.
            if row.get("kind") in (None, "call", BROKEN, ACCOUNT, UNKNOWN):
                continue
            self._known[(row["name"], row["size"])] = Result(
                row["name"],
                row["size"],
                row["kind"],
                row["seconds"],
                row["why"],
                row["served"],
            )

    def known(self, tier, size: str) -> Result | None:
        return self._known.get((tier.name, size))

    def record(self, tier, result: Result) -> None:
        with self._lock:
            append(
                self.path,
                {
                    "name": result.name,
                    "model": tier.model,
                    "key": tier.api_key_env,  # the name of the variable, no secret
                    "size": result.size,
                    "kind": result.kind,
                    "seconds": result.seconds,
                    "why": result.why,
                    "served": result.served,
                    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                },
            )
            print(
                f"{result.name:44s} {result.size:5s} {result.seconds:6.1f}s "
                f"{result.kind:8s} {result.why[:90]}",
                flush=True,
            )


def chosen(args) -> list:
    wanted = [t for t in R.CHAIN if args.dead or t.name not in R.KNOWN_DEAD]
    # The other Google keys are other accounts of the same models (D113).
    wanted = [t for t in wanted if " (key " not in t.name]
    if args.only:
        wanted = [
            t for t in wanted if any(o.lower() in t.name.lower() for o in args.only)
        ]
    else:
        wanted = [t for t in wanted if not is_scarce(t)]
    if args.providers:
        starts = tuple(p.upper() for p in args.providers)
        wanted = [t for t in wanted if t.api_key_env.startswith(starts)]
    return wanted


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--quick", action="store_true", help="one short call per tier")
    ap.add_argument("--only", nargs="*", help="tier names that contain one of these")
    ap.add_argument("--providers", nargs="*", help="key name starts, e.g. literouter")
    ap.add_argument("--dead", action="store_true", help="the known dead tiers too")
    ap.add_argument("--again", action="store_true", help="repeat the calls of today")
    ap.add_argument("--no-save", action="store_true", help="do not write the history")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-network-check", action="store_true")
    args = ap.parse_args()
    load_env()

    jobs = [
        Job(
            t,
            QUICK if args.quick else FULL,
            expect_refusal=t.name in R.KNOWN_DEAD,
            keys=on_every_key(t, R.CHAIN, date.today().toordinal()),
            patient=is_scarce(t),
        )
        for t in chosen(args)
    ]
    lanes: dict[str, list[Job]] = {}
    for job in jobs:
        lanes.setdefault(lane_key(job.tier), []).append(job)
    calls = sum(len(j.sizes) for j in jobs)
    print(f"{len(jobs)} tiers in {len(lanes)} lanes, at most {calls} calls")
    if args.dry_run:
        for lane, members in lanes.items():
            print(f"  {lane}: " + ", ".join(j.tier.name for j in members))
        return
    if not args.no_network_check:
        check_network()

    log = Log(log_of(today()), again=args.again)
    results = Run(record=log.record, known=log.known).go(jobs)
    if not args.no_save:
        past = history.load()
        for name, found in results.items():
            past = history.add_sitting(past, name, today(), found)
        history.save(past)
    print(f"\nlog: {log.path}")
    for name, found in results.items():
        good = sum(r.ok for r in found)
        print(f"  {name:44s} {good} of {len(found)}  {found[-1].kind}")


if __name__ == "__main__":
    main()
