"""What the weekly job may change, decided from the lists and the test calls.

No network and no files here: `plan` says what to call, `decide` says what follows.
The rules (D185, D187):

- REMOVED only when the provider does not list the model any more AND a call was
  refused. A list that could not be read, a broken connection, a spent quota or a
  refused account say nothing: UNKNOWN, and nothing changes.
- More than a third of a provider's models at once: change nothing there, warn.
- BACK: a dead or new model that is listed and gives 4 of 5 good calls. It is trusted
  at once (D189): it has no bad history, and later weeks can still move it.
- Trust moves with 2 of the last 3 sittings (history.py).
- A NEW model is only shown to a person, once.
- A Google model is spread over our keys (D192): each call goes to another key, so a
  strong model with 20 calls a day gives at most one call of each key to the test.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from scripts.routing import history
from scripts.routing.calls import (
    ACCOUNT,
    ACCOUNT_REFUSED,
    BROKEN,
    FULL,
    LOCAL,
    QUICK,
    QUOTA,
    REFUSED,
    SAYS_NOTHING,
    UNKNOWN,
    Job,
    Result,
    on_every_key,
    provider_key,
)
from scripts.routing.free_lists import Report
from scripts.routing.names import family_of, family_of_id

REMOVED, BACK, NEW = "REMOVED", "BACK", "NEW TO CHECK"
TRUSTED, NOT_TRUSTED, NOT_KNOWN = "TRUSTED", "NOT TRUSTED", "UNKNOWN"

# About 60 units a day for the whole account, and a burst blocks it for minutes: one
# short call each. So the job never makes one of its models trusted: a person does.
ONE_CALL_ONLY = ("BAZAARLINK",)
NEW_PER_PROVIDER = 5  # test calls to new ids; the others are shown without one
SHARE = 1 / 3
SCORE = "score: check artificialanalysis.ai"


@dataclass(frozen=True, slots=True)
class Row:
    """One line of the table in the pull request."""

    label: str
    model: str
    provider: str
    reason: str
    test: str = ""


@dataclass(slots=True)
class Decision:
    rows: list[Row] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    # tier name -> the reason that is written in state.py
    to_dead: dict[str, str] = field(default_factory=dict)
    to_not_trusted: dict[str, str] = field(default_factory=dict)
    to_trusted: list[str] = field(default_factory=list)
    to_live: list[str] = field(default_factory=list)  # out of DEAD, trusted
    data: dict = field(default_factory=dict)  # the new model_history.json
    new_ids: bool = False

    @property
    def changes_state(self) -> bool:
        return bool(
            self.to_dead or self.to_not_trusted or self.to_trusted or self.to_live
        )


MEANING = {
    QUOTA: "its free calls are used up now",
    BROKEN: "the connection broke",
    ACCOUNT: "the provider refuses our account",
    LOCAL: "our own code refused the call",
    UNKNOWN: "not asked",
}


def short(results: list[Result]) -> str:
    """The test in a few words of OUR OWN: no text of a provider goes in a file."""
    if not results:
        return "no test call"
    good = [r for r in results if r.ok]
    last = results[-1]
    if last.kind == UNKNOWN and len(results) == 1:
        return "not asked, no time or its provider was stopped"
    if all(r.kind in SAYS_NOTHING for r in results):
        return f"no result: {MEANING[last.kind]}"
    if len(good) == len(results):
        return f"{len(good)} of {len(results)} calls good"
    status = re.search(r"HTTP (\d{3})", last.why)
    code = f" (HTTP {status[1]})" if status else ""
    return f"{len(good)} of {len(results)} calls good, the last: {last.kind}{code}"


def _first_keys(chain) -> list:
    return [t for t in chain if " (key " not in t.name]


def _last_day(data: dict, name: str) -> str:
    sittings = data["sittings"].get(name)
    return sittings[-1]["day"] if sittings else ""


def _candidate_name(provider: str, model_id: str) -> str:
    # Two providers can offer the same id, and each has its own test.
    return f"new: {provider} {model_id}"


def candidate(sibling, model_id: str):
    """A tier for a new id, made from another model of the same provider."""
    name = _candidate_name(provider_key(sibling), model_id)
    return dataclasses.replace(sibling, name=name, model=model_id)


def plan(
    reports: Iterable[Report],
    chain,
    dead,
    not_trusted,
    data: dict,
    *,
    is_scarce,
    turn: int = 0,
) -> list[Job]:
    """The calls of this week, the most important first in each lane.

    The order says what is left for next week when a provider or the job is stopped:
    the models that wait longest for a test come first in their group. `turn` is the
    number of the week: it moves the Google key that begins.
    """
    reports = list(reports)
    gone = {name for r in reports for name in r.gone}
    back = {name for r in reports for name in r.back}
    first: list[Job] = []
    steady: list[Job] = []
    waiting: list[Job] = []
    for place, t in enumerate(_first_keys(chain)):
        one_call = t.api_key_env.startswith(ONE_CALL_ONLY)
        keys = on_every_key(t, chain, turn + place)
        strong = is_scarce(t)
        if t.name in gone:
            job = Job(t, QUICK, expect_refusal=True, keys=keys, patient=strong)
            first.append(job)
        elif t.name in back:
            waiting.append(Job(t, FULL, keys=keys, patient=strong))
        elif t.name in dead:
            continue
        elif strong or (t.name in not_trusted and not one_call):
            waiting.append(Job(t, FULL, keys=keys, patient=strong))
        else:
            more = () if one_call else tuple(s for s in FULL if s not in QUICK)
            steady.append(Job(t, QUICK, if_bad=more, keys=keys))
    for group in (steady, waiting):
        group.sort(key=lambda job: _last_day(data, job.tier.name))
    return [*first, *steady, *waiting, *_new_jobs(reports, chain, data)]


def _new_jobs(reports: list[Report], chain, data: dict) -> list[Job]:
    jobs = []
    for r in reports:
        ours = [t for t in _first_keys(chain) if provider_key(t) == r.provider]
        if not r.priced or not ours or r.provider in ONE_CALL_ONLY:
            continue  # not known to be free, or too small an allowance: no call
        for model_id in _unseen(r, data)[:NEW_PER_PROVIDER]:
            jobs.append(Job(candidate(ours[0], model_id), QUICK))
    return jobs


def _unseen(report: Report, data: dict) -> list[str]:
    """New ids that nobody was shown, the names we do not know first: a strong new
    model is one of those, and it must not stand under twenty old ones."""
    seen = set(data["seen"].get(report.provider.lower(), []))
    fresh = [i for i in report.new if i not in seen]
    return sorted(fresh, key=lambda i: family_of_id(i) is not None)


def decide(
    reports: Iterable[Report],
    results: dict[str, list[Result]],
    chain,
    dead,
    not_trusted,
    data: dict,
    day: str,
    *,
    is_scarce=lambda tier: False,
) -> Decision:
    """Everything that follows from the lists and the calls of one day."""
    reports = list(reports)
    out = Decision()
    chain = _first_keys(chain)
    for name in (t.name for t in chain):
        data = history.add_sitting(data, name, day, results.get(name, []))

    for r in reports:
        _account_warning(r.provider, results, chain, out)
        if r.ids is None:
            why = f"its list could not be read: {r.why}"
            out.rows.append(Row(NOT_KNOWN, "(all its models)", r.provider, why))
            continue
        _removed(r, results, chain, dead, day, out)
        _back(r, results, day, out)
        data = _new(r, results, data, out)

    strong = {t.name for t in chain if is_scarce(t)}
    _trust(chain, dead, not_trusted, data, day, results, out, strong)
    out.data = data
    return out


def _account_warning(provider: str, results, chain, out: Decision) -> None:
    for t in chain:
        if provider_key(t) != provider:
            continue
        found = results.get(t.name, [])
        refused = [r for r in found if r.kind == ACCOUNT]
        if refused and provider == "GOOGLE":  # one of several accounts
            out.warnings.append(f"GOOGLE refuses one of our keys: {refused[0].why}")
            return
        if refused:
            out.warnings.append(
                f"{provider}: {ACCOUNT_REFUSED}. None of its models could be tested, "
                f"and none of them answers LabPilot. It says: {refused[0].why}"
            )
            return


def _removed(r: Report, results, chain, dead, day: str, out: Decision) -> None:
    ours = {t.name: t for t in chain if provider_key(t) == r.provider}
    live = [name for name in ours if name not in dead]
    refused = [n for n in r.gone if any(x.kind == REFUSED for x in results.get(n, []))]
    # One model is never "too many", also when a provider has only two.
    too_many = len(refused) > max(1, SHARE * len(live))
    if too_many:
        out.warnings.append(
            f"{r.provider}: {len(refused)} of its {len(live)} models are gone at once "
            f"({', '.join(refused)}). That is more than a third, so nothing was "
            "changed there. Is it true? Then move their lines to DEAD in state.py."
        )
    for name in r.gone:
        test = short(results.get(name, []))
        if name not in refused:
            why = "not listed any more, but no call was refused: it stays"
            out.rows.append(Row(NOT_KNOWN, name, r.provider, why, test))
        elif too_many:
            why = "gone, but too many at once: nothing changed"
            out.rows.append(Row(NOT_KNOWN, name, r.provider, why, test))
        else:
            out.to_dead[name] = f"{day}: not listed, a call was refused"
            family = family_of(name)
            others = [
                n
                for n in (t.name for t in chain)
                if n != name
                and n not in dead
                and n not in out.to_dead
                and family_of(n) == family
            ]
            why = "not listed any more, and a call was refused"
            if not others:
                why += "; no other provider of ours has this model"
            out.rows.append(Row(REMOVED, name, r.provider, why, test))


def _back(r: Report, results, day: str, out: Decision) -> None:
    not_tested = []
    for name in r.back:
        found = results.get(name, [])
        if all(x.kind in SAYS_NOTHING for x in found):
            not_tested.append(name)
            continue
        good = sum(x.ok for x in found)
        if good >= history.GOOD_CALLS:
            out.to_live.append(name)
            why = "it is listed and it answers; LabPilot uses it again"
            out.rows.append(Row(BACK, name, r.provider, why, short(found)))
        else:
            why = "listed again, but the test did not pass: it stays dead"
            out.rows.append(Row(NOT_KNOWN, name, r.provider, why, short(found)))
    if not_tested:  # one line for all: nobody can do anything with twenty of them
        names = ", ".join(n.removesuffix(")").split(" (")[0] for n in not_tested)
        why = f"listed again, but they could not be tested, so they stay dead: {names}"
        test = short(results.get(not_tested[0], []))
        count = len(not_tested)
        model = f"{count} dead model{'s' if count > 1 else ''}"
        out.rows.append(Row(NOT_KNOWN, model, r.provider, why, test))


def _new(r: Report, results, data: dict, out: Decision) -> dict:
    fresh = _unseen(r, data)
    for model_id in fresh:
        family = family_of_id(model_id)
        why = f"we know it: {family}" if family else f"unknown name; {SCORE}"
        if not r.priced:
            why += "; the list states no price"
        test = short(results.get(_candidate_name(r.provider, model_id), []))
        out.rows.append(Row(NEW, model_id, r.provider, why, test))
    if not fresh:
        return data
    out.new_ids = True
    key = r.provider.lower()
    seen = sorted({*data["seen"].get(key, []), *fresh})
    return {**data, "seen": {**data["seen"], key: seen}}


def _trust(
    chain, dead, not_trusted, data, day, results, out: Decision, strong: set[str]
) -> None:
    for t in chain:
        name = t.name
        if name in dead or name in out.to_dead or not results.get(name):
            continue
        now = name not in not_trusted
        then = history.trust(data, name, now, strong=name in strong)
        if then == now:
            continue
        test = short(results[name])
        if then:
            out.to_trusted.append(name)
            why = "good in 2 of its last 3 sittings"
            out.rows.append(Row(TRUSTED, name, provider_key(t), why, test))
        else:
            bad = "3 of its last 4" if name in strong else "2 of its last 3"
            out.to_not_trusted[name] = f"{day}: bad in {bad} sittings"
            why = f"bad in {bad} sittings; it is asked last"
            out.rows.append(Row(NOT_TRUSTED, name, provider_key(t), why, test))


# ------------------------------------------------------------------- state.py


def _without(text: str, name: str) -> str:
    return re.sub(rf'^    "{re.escape(name)}": ".*",\n', "", text, flags=re.MULTILINE)


def _with(text: str, table: str, name: str, reason: str) -> str:
    start = text.index(f"\n{table}: dict[str, str] = {{\n")
    end = text.index("\n}\n", start) + 1
    return f'{text[:end]}    "{name}": "{reason}",\n{text[end:]}'


def new_state(text: str, decision: Decision) -> str:
    """state.py with the changes, one line for each model, the rest as it was."""
    moves = [("DEAD", decision.to_dead), ("NOT_TRUSTED", decision.to_not_trusted)]
    for table, names in moves:
        for name, reason in names.items():
            if re.search(r'["\\\n]', name + reason):
                raise ValueError(f"this cannot be written in state.py: {name!r}")
            text = _with(_without(text, name), table, name, reason)
    for name in [*decision.to_trusted, *decision.to_live]:
        text = _without(text, name)
    return text
