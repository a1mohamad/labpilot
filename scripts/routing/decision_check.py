"""The weekly check of the decision models: do they work, and are there new ones?

    python -m scripts.routing.decision_check      ask them now, change nothing

A decision model gives a probability for each answer of a fixed list. So the test is
three small texts with questions whose answers we know: a call is good when EVERY answer
is right. That says "it works"; how good it is on our tasks is measured in the redesign.

The words are those of the chat models. A new model needs 3 good calls of 3 to be added;
dead, back and trusted follow the same rules (decisions.py, history.py). A deleted line
never comes back (refused.py). Free only: Google and Cloudflare give our accounts an
allowance, and Jev is asked through our own proxy when its address is set (it is not on
GitHub).
"""

from __future__ import annotations

import dataclasses
import os
import statistics
import threading
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from labpilot.llm.decisions import DecisionModel, choice, decide, on_key, score, yes_no
from labpilot.llm.decisions.models import (
    DEAD,
    DECISION_MODELS,
    NOT_TRUSTED,
    TRUSTED,
    Known,
)
from labpilot.llm.errors import LLMError
from labpilot.llm.registry import GOOGLE_KEYS
from scripts.routing import history
from scripts.routing.calls import (
    BROKEN,
    EMPTY,
    OK,
    REFUSED,
    SAYS_NOTHING,
    UNKNOWN,
    Result,
    kind_of,
    the_app_asks_again,
)
from scripts.routing.decisions import SHARE, short
from scripts.routing.free_lists import Report
from scripts.routing.refused import decision_key

CLIENTS = ("GOOGLE", "CLOUDFLARE")  # the lists of providers we can ask
TIMEOUT = (10.0, 30.0)
ALL_CHECKS = 180.0  # seconds for all of them together
RIGHT = 0.7  # a "yes" is right from here, a "no" up to 1 - RIGHT

# (text, questions, the right answers). Clear for a person, so a working model has them.
CASES = (
    (
        "The blue mug I ordered on Monday arrived in many pieces.",
        {
            "broken": yes_no("Did the mug arrive broken?"),
            "plane": yes_no("Is the text about an airplane?"),
            "item": choice(
                "What was ordered?",
                {"mug": "a cup to drink from", "shoes": "to wear", "book": "to read"},
            ),
        },
        {"broken": True, "plane": False, "item": "mug"},
    ),
    (
        "def add(a, b):\n    return a - b\n\nThe documentation says: returns the sum.",
        {
            "differs": yes_no("Does the code do something else than its text says?"),
            "language": choice(
                "Which programming language is it?",
                {"python": "Python", "java": "Java", "sql": "SQL"},
            ),
        },
        {"differs": True, "language": "python"},
    ),
    (
        "Paper: learning rate 0.001, batch size 32. Code: lr = 0.001, batch_size = 32.",
        {
            "same_rate": yes_no("Do the paper and the code use one learning rate?"),
            "tree": yes_no("Does the text describe how a tree grows?"),
            "fit": score(
                "How well does the code fit the paper?",
                ["the values differ", "some values differ", "all values are the same"],
            ),
        },
        {"same_rate": True, "tree": False, "fit": 2},
    ),
)


def _is_right(value: float | str, wanted: bool | str | int) -> bool:
    if isinstance(wanted, bool):
        return value >= RIGHT if wanted else value <= 1 - RIGHT
    if isinstance(wanted, str):
        return value == wanted
    return abs(value - wanted) <= 0.5


def ask(model: DecisionModel, case: int) -> Result:
    """One call of the test, with the words of calls.py."""
    text, questions, wanted = CASES[case]
    size = f"case {case + 1}"
    started = time.monotonic()
    try:
        answers = decide(model, text, questions, timeout=TIMEOUT)
    except LLMError as exc:
        seconds = round(time.monotonic() - started, 2)
        kind = EMPTY if "missing or not allowed" in str(exc) else kind_of(exc)
        why = " ".join(str(exc).split())[:300]
        again = the_app_asks_again(exc, seconds)
        return Result(model.name, size, kind, seconds, why, again=again)
    seconds = round(time.monotonic() - started, 2)
    wrong = [k for k, right in wanted.items() if not _is_right(answers[k].value, right)]
    if wrong:
        why = f"a wrong answer: {', '.join(wrong)}"
        return Result(model.name, size, EMPTY, seconds, why)
    return Result(model.name, size, OK, seconds)


# What a call to each provider needs. The workflow must hand all of it to the job.
NEEDS = {
    "GOOGLE": ("GOOGLE_API_KEY",),
    "CLOUDFLARE": ("CLOUDFLARE_API_KEY", "CLOUDFLARE_ACCOUNT_ID"),
    "NETLIFY": ("JEV_PROXY_URL", "JEV_PROXY_SECRET"),
}


def has_key(model: DecisionModel) -> bool:
    return all(os.environ.get(name, "").strip() for name in NEEDS[model.provider])


def ask_all(
    models: Iterable[DecisionModel],
    ask: Callable[[DecisionModel, int], Result] = ask,
    *,
    turn: int = 0,
    limit: float = ALL_CHECKS,
    wait: float = 1.0,
) -> dict[str, list[Result]]:
    """All models at the same time, three calls each. A Google call goes to the next key
    each time. After `limit` seconds the job goes on without the missing answers."""
    results: dict[str, list[Result]] = {m.name: [] for m in models}

    def one(model: DecisionModel, place: int) -> None:
        for case in range(len(CASES)):
            asked = model
            if model.provider == "GOOGLE":
                key = GOOGLE_KEYS[(turn + place + case) % len(GOOGLE_KEYS)]
                asked = on_key(model, key)
            result = ask(asked, case)
            if result.kind == BROKEN or result.again:  # once more, as in calls.py
                time.sleep(wait)
                result = ask(asked, case)
            results[model.name].append(result)
            if result.kind == REFUSED:
                return  # the other cases get the same answer

    threads = [
        threading.Thread(target=one, args=(m, i), daemon=True)
        for i, m in enumerate(models)
    ]
    ends = time.monotonic() + limit
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(max(0.0, ends - time.monotonic()))
    late = "no time left for this job"
    return {
        name: list(found) or [Result(name, "", UNKNOWN, 0.0, late)]
        for name, found in results.items()
    }


@dataclass(frozen=True, slots=True)
class Row:
    label: str  # "" when nothing changed
    name: str
    works: str
    seconds: str
    why: str = ""


@dataclass(slots=True)
class Outcome:
    models: tuple[Known, ...] = ()
    rows: list[Row] = field(default_factory=list)
    changed: bool = False
    data: dict = field(default_factory=dict)


def _all(reports: Iterable[Report]) -> dict[str, Report]:
    return {r.provider: r for r in reports}


def to_ask(
    reports: Iterable[Report],
    refused: set[str],
    known: Iterable[Known] = DECISION_MODELS,
    ready: Callable[[DecisionModel], bool] = has_key,
) -> tuple[DecisionModel, ...]:
    """The known ones and the new ones of the lists. A dead one only when listed."""
    lists = _all(reports)
    models = []
    for k in known:
        r = lists.get(k.provider)
        listed = r is not None and k.model in r.decisions
        if k.state != DEAD or listed:
            models.append(k.decision_model)
    ours = {(k.provider, k.model) for k in known}
    for provider in CLIENTS:
        r = lists.get(provider)
        for model_id in sorted(r.decisions) if r else ():
            new = (provider, model_id) not in ours
            if new and decision_key(provider, model_id) not in refused:
                models.append(DecisionModel(provider, model_id))
    return tuple(m for m in models if ready(m))


def _seconds(results: list[Result]) -> float | None:
    good = [r.seconds for r in results if r.ok]
    return round(statistics.median(good), 1) if good else None


def conclude(
    reports: Iterable[Report],
    results: dict[str, list[Result]],
    data: dict,
    day: str,
    refused: set[str],
    known: Iterable[Known] = DECISION_MODELS,
) -> Outcome:
    """The new list, and one row for each model that was asked."""
    known = tuple(known)
    lists = _all(reports)
    out = Outcome()
    lines: list[Known] = []
    gone = _really_gone(known, lists, results)
    for k in known:
        found = results.get(k.name, [])
        if not found:  # not asked: no key on this machine, or dead and not listed
            lines.append(k)
            continue
        data = history.add_sitting(data, k.name, day, found)
        new, label, why = _next(k, k in gone, found, data, day)
        out.rows.append(_row(label, k.name, found, why))
        out.changed |= new.state != k.state
        lines.append(new)

    ours = {k.name for k in known}
    for name, found in results.items():
        if name in ours:
            continue
        model = _new_model(name, lists, refused)
        if model is None:
            continue
        if len(found) == len(CASES) and all(r.ok for r in found):
            seconds = _seconds(found) or 0.0
            why = f"{day}: new, {len(found)} of {len(found)} tests right"
            lines.append(Known(model.provider, model.model, TRUSTED, seconds, why))
            data = history.add_sitting(data, name, day, found)
            key = decision_key(model.provider, model.model)
            data = {**data, "offered": {**data["offered"], key: 1}}
            out.changed = True
            out.rows.append(_row("ADDED", name, found, "new and free for our account"))
        else:
            out.rows.append(_row("UNKNOWN", name, found, "new; it is not added"))
    out.models, out.data = tuple(lines), data
    return out


def _really_gone(known, lists, results) -> set[Known]:
    """Not listed any more AND a call was refused; too many at once is not believed."""
    gone = set()
    for provider in {k.provider for k in known}:
        r = lists.get(provider)
        if r is None or r.ids is None:
            continue
        live = [k for k in known if k.provider == provider and k.state != DEAD]
        lost = {
            k
            for k in live
            if k.model not in r.decisions
            and any(x.kind == REFUSED for x in results.get(k.name, []))
        }
        # The same net as for the chat models (decisions.py): more than a third at once.
        if len(lost) <= max(1, SHARE * len(live)):
            gone |= lost
    return gone


def _next(k: Known, gone: bool, found, data, day) -> tuple[Known, str, str]:
    """(its line of tomorrow, the label, why)"""
    seconds = _seconds(found)
    k = dataclasses.replace(k, seconds=k.seconds if seconds is None else seconds)
    if gone:
        why = f"{day}: not listed, a call was refused"
        return dataclasses.replace(k, state=DEAD, why=why), "REMOVED", why
    if k.state == DEAD:
        if len(found) == len(CASES) and all(r.ok for r in found):
            why = f"{day}: listed again, {len(found)} tests right"
            return dataclasses.replace(k, state=TRUSTED, why=why), "BACK", why
        return k, "", "it is dead, and the test did not pass"
    now = k.state == TRUSTED
    then = trusted(data, k.name, now)
    if then == now:
        # The day in the line is the day of the last good test, not of the first one.
        if len(found) == len(CASES) and all(r.ok for r in found):
            why = f"{day}: {len(found)} of {len(found)} tests right"
            k = dataclasses.replace(k, why=why)
        return k, "", ""
    if then:
        why = f"{day}: good in 2 of its last 3 weeks"
        return dataclasses.replace(k, state=TRUSTED, why=why), "TRUSTED", why
    why = f"{day}: bad in 2 of its last 3 weeks"
    return dataclasses.replace(k, state=NOT_TRUSTED, why=why), "NOT TRUSTED", why


def trusted(data: dict, name: str, now: bool) -> bool:
    """The rule of history.trust, for a test of three calls."""
    if now:
        return history.trust(data, name, True)
    last = data["sittings"].get(name, [])[-history.RECENT :]
    return sum(history.good_calls(s) >= len(CASES) for s in last) >= 2


def _new_model(name, lists, refused) -> DecisionModel | None:
    for provider in CLIENTS:
        r = lists.get(provider)
        for model_id in r.decisions if r else ():
            model = DecisionModel(provider, model_id)
            if model.name == name and decision_key(provider, model_id) not in refused:
                return model
    return None


def _row(label: str, name: str, found: list[Result], why: str) -> Row:
    good = [r for r in found if r.ok]
    if all(r.kind in SAYS_NOTHING for r in found):
        works = "not known"
    else:
        works = "works" if len(good) == len(found) else "does not work"
        if good and len(good) < len(found):
            works = "works sometimes"
    seconds = _seconds(found)
    test = short(found)
    return Row(
        label,
        name,
        f"{works} ({test})",
        "" if seconds is None else f"{seconds:g}",
        why,
    )


def main() -> None:
    from labpilot.llm import registry as R
    from scripts.routing._common import check_network, load_env, today
    from scripts.routing.free_lists import read_all
    from scripts.routing.refused import load

    load_env()
    check_network(required=False)
    reports, refused = read_all(R.CHAIN, R.KNOWN_DEAD), load()
    for r in reports:
        if r.ids is None and r.provider in CLIENTS:
            print(f"{r.provider}: its list could not be read ({r.why})")
    results = ask_all(to_ask(reports, refused))
    outcome = conclude(reports, results, history.load(), today(), refused)
    for row in outcome.rows:
        print(f"{row.label:12s} {row.name:44s} {row.seconds:>5s} s  {row.works}")
    for name, found in results.items():
        for r in found:
            if not r.ok:
                print(f"  {name} {r.size}: {r.kind} {r.why}")


if __name__ == "__main__":
    main()
