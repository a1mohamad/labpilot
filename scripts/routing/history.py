"""The last three sittings of every model, and what they say: trust and speed.

A SITTING is one day of test calls to one model. The file (model_history.json, in
git) keeps the last three for each tier, because "trusted in 2 of 3 sittings" needs a
memory that outlives one run, and the weekly job runs on a new machine every time.

    {"sittings": {"Hy4 Flash (LiteRouter)": [{"day": "2026-12-23",
                                              "calls": {"100": 3.1, "4k": null}}]},
     "seen": {"literouter": ["some-new-model:free"]}}

A number is the seconds of a good call, null is a call the MODEL failed. Calls that
say nothing about the model (a broken connection, a spent quota, never asked) are not
written at all. `seen` holds the ids that a pull request already showed to a person.
"""

from __future__ import annotations

import json
import statistics
from dataclasses import dataclass
from pathlib import Path

from scripts.routing.calls import SAYS_NOTHING, Result

FILE = Path(__file__).with_name("model_history.json")
KEEP = 4  # stored; most rules look at the last RECENT of them
RECENT = 3
FULL_SITTING = 5
GOOD_CALLS = 4  # of 5
ENOUGH_CALLS = 3  # fewer good calls do not move a speed: one call is noise


def load(path: Path = FILE) -> dict:
    if not path.exists():
        return {"sittings": {}, "seen": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {"sittings": data.get("sittings", {}), "seen": data.get("seen", {})}


def as_text(data: dict) -> str:
    """One line for each tier, so a pull request is easy to read."""
    lines = ["{", ' "sittings": {']
    rows = sorted(data["sittings"].items())
    lines += [
        f"  {json.dumps(name)}: {json.dumps(found)}{',' if i < len(rows) - 1 else ''}"
        for i, (name, found) in enumerate(rows)
    ]
    lines += [" },", ' "seen": {']
    seen = sorted(data["seen"].items())
    lines += [
        f"  {json.dumps(name)}: {json.dumps(sorted(ids))}"
        f"{',' if i < len(seen) - 1 else ''}"
        for i, (name, ids) in enumerate(seen)
    ]
    return "\n".join([*lines, " }", "}"]) + "\n"


def save(data: dict, path: Path = FILE) -> None:
    path.write_text(as_text(data), encoding="utf-8", newline="\n")


def merge(mine: dict, other: dict) -> dict:
    """The sittings of both (the job's own branch may know newer ones than main).

    `seen` is taken from `mine` only: an id that waits in a pull request which nobody
    merged has not been read by a person.
    """
    sittings = {}
    for name in {**mine["sittings"], **other["sittings"]}:
        days = {
            s["day"]: s
            for source in (other, mine)
            for s in source["sittings"].get(name, [])
        }
        sittings[name] = [days[d] for d in sorted(days)][-KEEP:]
    return {"sittings": sittings, "seen": mine["seen"]}


def add_sitting(data: dict, name: str, day: str, results: list[Result]) -> dict:
    """`data` with the calls of one day. A day that says nothing leaves no trace."""
    calls = {
        r.size: (r.seconds if r.ok else None)
        for r in results
        if r.kind not in SAYS_NOTHING
    }
    if not calls:
        return data
    past = [s for s in data["sittings"].get(name, []) if s["day"] != day]
    same_day = [s for s in data["sittings"].get(name, []) if s["day"] == day]
    if same_day:  # a second run of the day adds its sizes to the first
        calls = {**same_day[0]["calls"], **calls}
    kept = [*past, {"day": day, "calls": calls}][-KEEP:]
    return {**data, "sittings": {**data["sittings"], name: kept}}


def is_full(sitting: dict) -> bool:
    calls = sitting["calls"].values()
    # Two failures end a sitting early, because 4 of 5 is out of reach by then.
    return len(calls) >= FULL_SITTING or sum(c is None for c in calls) >= 2


def is_good(sitting: dict) -> bool:
    calls = sitting["calls"].values()
    if len(calls) < FULL_SITTING:
        return all(c is not None for c in calls)
    # A share, because a sitting made by hand can hold more than five calls.
    return sum(c is not None for c in calls) >= GOOD_CALLS / FULL_SITTING * len(calls)


def trust(data: dict, name: str, trusted_now: bool, strong: bool = False) -> bool:
    """Trusted in 2 of the last 3 sittings; until they say so, nothing changes.

    A trusted model keeps its place with one good short call a week, and loses it
    after two bad sittings of three. A model that LOST its trust has to show two FULL
    good sittings: it has a bad history. A new model does not come here (D189).

    `strong`: the Gemini models with 20 calls a day lose their trust after 3 bad
    sittings of 4 (D193). They fail because Google is busy, and they are kept for the
    hard tasks.
    """
    last = data["sittings"].get(name, [])[-(KEEP if strong else RECENT) :]
    if trusted_now:
        return sum(not is_good(s) for s in last) < (3 if strong else 2)
    return sum(is_good(s) and is_full(s) for s in last) >= 2


@dataclass(frozen=True, slots=True)
class Speed:
    seconds: float | None  # None: too few good calls to say
    big_seconds: float | None
    valid: float | None


def speed(data: dict, name: str, enough: int = ENOUGH_CALLS) -> Speed:
    calls = [
        (size, seconds)
        for sitting in data["sittings"].get(name, [])[-RECENT:]
        for size, seconds in sitting["calls"].items()
    ]
    good = [(size, s) for size, s in calls if s is not None]
    big = [s for size, s in good if size in ("4k", "long")]
    return Speed(
        seconds=statistics.median(s for _, s in good) if len(good) >= enough else None,
        big_seconds=statistics.median(big) if big else None,
        valid=len(good) / len(calls) if len(calls) >= enough else None,
    )
