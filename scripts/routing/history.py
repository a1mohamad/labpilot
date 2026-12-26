"""The last three sittings of every model, and what they say: trust and speed.

A SITTING is one day of test calls to one model. The file (model_history.json, in
git) keeps the last three for each tier, because "trusted in 2 of 3 sittings" needs a
memory that outlives one run, and the weekly job runs on a new machine every time.

    {"sittings": {"Hy4 Flash (LiteRouter)": [{"day": "2026-12-23",
                                              "calls": {"100": 3.1, "4k": null}}]},
     "seen": {"literouter": ["some-new-model:free"]},
     "offered": {"LITEROUTER glm-5.5:free": 5},
     "refused": ["KILO some-model:free"],
     "daily": {"LITEROUTER glm-5.5:free": 100}}

A number is the seconds of a good call, null is a call the MODEL failed. Calls that
say nothing about the model (a broken connection, a spent quota, never asked) are not
written at all. `seen` holds the ids that a pull request already showed to a person.
`offered` holds every line that the job wrote in a data file (refused.py): when the line
is gone later, a person has deleted it. `refused` is a copy of refused_models.txt: when
a key stands here and not in that file, a person has allowed the model again. `daily`:
the calls a day that a provider states for a model (daily_limits.py).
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
KEPT = ("sittings", "seen", "offered", "daily")
GOOD_CALLS = 4  # of 5
ENOUGH_CALLS = 3  # fewer good calls do not move a speed: one call is noise


def load(path: Path = FILE) -> dict:
    if not path.exists():
        return {"sittings": {}, "seen": {}, "offered": {}, "refused": [], "daily": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    found = {key: data.get(key, {}) for key in KEPT}
    return {**found, "refused": data.get("refused", [])}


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
    lines += [" },", ' "offered": {']
    offered = sorted(data["offered"].items())
    lines += [
        f"  {json.dumps(key)}: {json.dumps(value)}{',' if i < len(offered) - 1 else ''}"
        for i, (key, value) in enumerate(offered)
    ]
    lines += [" },", ' "daily": {']
    daily = sorted(data.get("daily", {}).items())
    lines += [
        f"  {json.dumps(key)}: {json.dumps(value)}{',' if i < len(daily) - 1 else ''}"
        for i, (key, value) in enumerate(daily)
    ]
    lines += [" },", f' "refused": {json.dumps(sorted(data["refused"]))}', "}"]
    return "\n".join(lines) + "\n"


def save(data: dict, path: Path = FILE) -> None:
    path.write_text(as_text(data), encoding="utf-8", newline="\n")


def merge(mine: dict, other: dict) -> dict:
    """The sittings of both (the job's own branch may know newer ones than main).

    The other parts are taken from `mine` only: what waits in a pull request that
    nobody merged has not been read by a person.
    """
    sittings = {}
    for name in {**mine["sittings"], **other["sittings"]}:
        days = {
            s["day"]: s
            for source in (other, mine)
            for s in source["sittings"].get(name, [])
        }
        sittings[name] = [days[d] for d in sorted(days)][-KEEP:]
    return {**mine, "sittings": sittings}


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


def verdict(sitting: dict) -> bool | None:
    """Was it a good sitting? None: too few calls count to say (D194).

    A call that says nothing about the model (a spent quota, a broken connection) is
    not in the sitting, so four calls or fewer are normal. One bad call is forgiven in
    a sitting of 3 or 4, as it is in one of 5. With one or two calls, a single bad one
    decides nothing; two bad calls are a bad sitting, because the test stops there.
    """
    calls = sitting["calls"].values()
    good = sum(c is not None for c in calls)
    bad = len(calls) - good
    if len(calls) >= FULL_SITTING:
        # A share, because a sitting made by hand can hold more than five calls.
        return good >= GOOD_CALLS / FULL_SITTING * len(calls)
    if bad == 0:
        return True  # one good call a week is enough for a trusted model
    if bad >= 2:
        return False
    return True if len(calls) >= 3 else None


def trust(data: dict, name: str, trusted_now: bool, strong: bool = False) -> bool:
    """Trusted in 2 of the last 3 sittings; until they say so, nothing changes.

    A trusted model keeps its place with one good short call a week, and loses it
    after two bad sittings of three. A model that LOST its trust has to show two good
    sittings of at least 4 good calls: it has a bad history. A new model does not come
    here (D189). A sitting that decides nothing is not one of the three.

    `strong`: the Gemini models with 20 calls a day lose their trust after 3 bad
    sittings of 4 (D193). They fail because Google is busy, and they are kept for the
    hard tasks.
    """
    said = [s for s in data["sittings"].get(name, []) if verdict(s) is not None]
    last = said[-(KEEP if strong else RECENT) :]
    if trusted_now:
        return sum(verdict(s) is False for s in last) < (3 if strong else 2)
    return sum(verdict(s) is True and good_calls(s) >= GOOD_CALLS for s in last) >= 2


def tests(data: dict, name: str) -> int:
    """How many sittings of this tier are stored."""
    return len(data["sittings"].get(name, []))


def good_calls(sitting: dict) -> int:
    return sum(c is not None for c in sitting["calls"].values())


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
