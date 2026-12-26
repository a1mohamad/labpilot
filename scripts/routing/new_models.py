"""New free models: which ones are tested, and which ones the job adds by itself.

No network and no files here. `find` looks at the lists, `jobs` says what to call, and
`decide` says what follows. The rules (D195, D196):

- Every new free id that no rule of names.py skips gets 5 real calls of 5 sizes. A list
  is not a proof, only a call is. At least 4 good calls -> it is added, trusted at once.
- A model with a strength below 3 is not tested and not added: one line names them all.
- At most 10 in one week, the strongest first. The others are named and wait.
- A model that a person deleted is never added again (refused.py).
- Bazaarlink allows about 60 units a day: one call, and it is only shown.
- A new name at Google that one of OUR models answers is not a new model: its reply says
  who answered, and both names share one quota.
- Limits come from the list of the provider. Where it states none for this id, the
  smallest ones that it states for another id of the SAME model are taken. Only when
  there is none, small safe numbers are taken and the table says "safe guess" (D240).
"""

from __future__ import annotations

import dataclasses
import re
import statistics
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from labpilot.llm.registry.added import SHOWN, AddedModel, is_normal_id, tiers_of
from scripts.routing import history
from scripts.routing.calls import (
    FULL,
    QUICK,
    SAYS_NOTHING,
    Job,
    Result,
    on_every_key,
    provider_key,
)
from scripts.routing.free_lists import Facts, Report
from scripts.routing.names import family_of_id, plain
from scripts.routing.refused import model_key
from scripts.routing.scores import effort_of
from scripts.routing.strength import WEAKEST, Strength

MOST_A_WEEK = 10
SAFE_CONTEXT, SAFE_OUTPUT = 32_768, 8_192
STATED, SAME_MODEL = "stated", "stated for the same model"
SAFE_GUESS = "safe guess"
# What OUR free account allows, whatever the model can do: 8,000 tokens a minute, and
# 1,000 to 2,000 of them for the answer (measured on Groq, 2026-12-23).
ACCOUNT_LIMIT = {"GROQ": (8_000, 2_000)}

# Their gateway function sets the output cap itself, so nothing is guessed there.
OUR_OUTPUT = ("ROUTEWAY", "TOKEN_HARBOR", "MISTRAL")
NOTHING = Facts()


@dataclass(frozen=True, slots=True)
class Candidate:
    """A new id that is worth a test."""

    model: AddedModel
    tiers: tuple  # the tier, and for Google its twins on the other keys
    seen: bool = False  # a pull request showed it already
    # Bazaarlink: one call, and a person decides.
    only_shown: bool = False

    @property
    def tier(self):
        return self.tiers[0]


@dataclass(slots=True)
class Found:
    candidates: list[Candidate] = field(default_factory=list)
    weak: list[str] = field(default_factory=list)  # names
    refused: list[str] = field(default_factory=list)
    strange: list[str] = field(default_factory=list)  # ids that cannot be used
    ours: frozenset[str] = frozenset()  # the Google models that we have


@dataclass(frozen=True, slots=True)
class Added:
    """One row of the table of added models."""

    model: AddedModel
    good: int
    calls: int
    seconds: float


@dataclass(slots=True)
class News:
    added: list[Added] = field(default_factory=list)
    waiting: list[str] = field(default_factory=list)  # good, but over MOST_A_WEEK
    # provider -> "id (what the test said)"
    failed: dict[str, list[str]] = field(default_factory=dict)
    shown: dict[str, list[str]] = field(default_factory=dict)  # Bazaarlink
    first_time: bool = False  # a person has not seen one of the failed or shown ones
    data: dict = field(default_factory=dict)


def _once(ids: Iterable[str], facts: dict[str, Facts]) -> list[str]:
    """Each model once: the ":free" id wins, and an alias is the same model."""
    chosen: list[str] = []
    taken: set[str] = set()
    for model_id in sorted(ids, key=lambda i: (not i.endswith(":free"), i)):
        names = {plain(model_id)}
        names |= {plain(a) for a in facts.get(model_id, Facts()).aliases}
        if names & taken:
            continue
        taken |= names
        chosen.append(model_id)
    return chosen


def same_model(model_id: str, facts: dict[str, Facts]) -> Facts:
    """The smallest limits that this list states for the other ids of the same model.

    LiteRouter states nothing for "deepseek-flash", but the size of every other id of
    DeepSeek V4.1 Flash. The guess was 8,192 tokens of answer, so 8 of our 13 routes
    never asked one of the strongest free models (2026-12-26)."""
    family = family_of_id(model_id)
    others = [
        f
        for other, f in facts.items()
        if family and other != model_id and family_of_id(other) == family
    ]
    return Facts(
        min((f.context for f in others if f.context), default=None),
        min((f.output for f in others if f.output), default=None),
    )


def limits(
    provider: str, facts: Facts, others: Facts = NOTHING
) -> tuple[int, int, str]:
    """(window, output cap, STATED, SAME_MODEL or SAFE_GUESS). `others`: same_model."""
    if facts.context is None or facts.output is None:
        filled = Facts(facts.context or others.context, facts.output or others.output)
        if filled.context and filled.output:
            return *limits(provider, filled)[:2], SAME_MODEL
    stated = facts.context is not None
    context = facts.context or SAFE_CONTEXT
    output = min(facts.output or SAFE_OUTPUT, context)
    if provider in ACCOUNT_LIMIT:
        most, most_output = ACCOUNT_LIMIT[provider]
        context, output = min(context, most), min(output, most_output)
    # A stated window with no output cap is half a guess, so it is called one.
    known = facts.output is not None or provider in OUR_OUTPUT
    return context, output, STATED if stated and known else SAFE_GUESS


def _limits_here(provider: str, model_id: str, facts: dict[str, Facts]):
    own = facts.get(model_id, NOTHING)
    return limits(provider, own, same_model(model_id, facts))


def _line(provider: str, model_id: str, facts: dict[str, Facts], s: Strength, day: str):
    context, output, words = _limits_here(provider, model_id, facts)
    return AddedModel(
        provider=provider,
        model=model_id,
        family=s.family,
        strength=s.value,
        confidence=s.confidence,
        strength_from=s.source,
        context_window=context,
        max_output_tokens=output,
        limits=words,
        added=day,
    )


def _as_built(line: AddedModel) -> tuple[AddedModel, tuple]:
    """The line with the limits that the gateway function really sets."""
    tiers = tiers_of(line)
    built = dataclasses.replace(
        line,
        context_window=tiers[0].context_window,
        max_output_tokens=tiers[0].max_output_tokens,
    )
    return built, tiers


def find(
    reports: Iterable[Report],
    chain,
    refused: set[str],
    strength_of: Callable[..., Strength],
    data: dict,
    day: str,
) -> Found:
    """What the lists offer that we do not have, the strongest first."""
    google = (t.model for t in chain if provider_key(t) == "GOOGLE")
    out = Found(ours=frozenset(google))
    siblings = {provider_key(t): t for t in chain}
    for r in reports:
        seen = set(data["seen"].get(r.provider.lower(), []))
        for model_id in _once(r.new, r.facts):
            if model_key(r.provider, model_id) in refused:
                out.refused.append(f"{model_id} ({r.provider})")
                continue
            if not is_normal_id(model_id):
                out.strange.append(f"{model_id} ({r.provider})")
                continue
            sibling = siblings.get(r.provider)
            effort = effort_of(sibling) if sibling else "high"
            s = strength_of(model_id, effort=effort)
            if s.value < WEAKEST:
                shown = SHOWN.get(r.provider, r.provider.capitalize())
                out.weak.append(f"{plain(model_id)} ({shown})")
                continue
            line = _line(r.provider, model_id, r.facts, s, day)
            if r.provider in SHOWN:
                line, tiers = _as_built(line)
                c = Candidate(line, tiers, model_id in seen)
            elif sibling is None or model_id in seen:
                continue
            else:  # Bazaarlink: one call, once
                name = f"{model_id} ({r.provider.capitalize()})"
                tier = dataclasses.replace(sibling, name=name, model=model_id)
                c = Candidate(line, (tier,), only_shown=True)
            out.candidates.append(c)
    out.candidates.sort(key=lambda c: (-c.model.strength, c.seen, c.tier.name))
    return out


def jobs(found: Found, turn: int = 0) -> list[Job]:
    """The calls, the strongest model first. A Gemini that we do not know has perhaps 20
    calls a day, so each call goes to another key, as for the strong ones we know.

    A list is not a proof that a model is free, so a refusal is no surprise: three paid
    models in a row must not stop the test of the free ones behind them."""
    out = []
    for place, c in enumerate(found.candidates):
        keys = on_every_key(c.tier, c.tiers, turn + place)
        sizes = QUICK if c.only_shown else FULL
        job = Job(c.tier, sizes, expect_refusal=True, keys=keys, patient=bool(keys))
        out.append(job)
    return out


def second_name_of(c: Candidate, calls: list[Result], ours: frozenset[str]) -> str:
    """The model of ours that answered under this new name, or ""."""
    if c.model.provider != "GOOGLE":
        return ""  # elsewhere another id can have a quota of its own
    served = {r.served.removeprefix("models/") for r in calls if r.ok}
    return served.pop() if len(served) == 1 and served <= ours else ""


def _median(results: list[Result]) -> float:
    return round(statistics.median(r.seconds for r in results if r.ok), 1)


def decide(
    found: Found,
    results: dict[str, list[Result]],
    data: dict,
    day: str,
    short: Callable[[list[Result]], str],
) -> News:
    """`short`: the test in a few words of our own (decisions.short)."""
    out = News()
    passed: list[tuple[Candidate, Added]] = []
    seen = {k: set(v) for k, v in data["seen"].items()}
    for c in found.candidates:
        provider, model_id = c.model.provider, c.model.model
        calls = results.get(c.tier.name, [])
        good = sum(r.ok for r in calls)
        same = second_name_of(c, calls, found.ours)
        if good >= history.GOOD_CALLS and not c.only_shown and not same:
            row = Added(c.model, good, len(calls), _median(calls))
            passed.append((c, row))
            continue
        test = f"another name of {same}" if same else short(calls)
        words = f"{model_id} (strength {c.model.strength}; {test})"
        group = out.shown if c.only_shown else out.failed
        group.setdefault(provider, []).append(words)
        # A test that says nothing about the model is not worth a pull request.
        said = any(r.kind not in SAYS_NOTHING for r in calls)
        if said and model_id not in seen.get(provider.lower(), set()):
            out.first_time = True
            seen.setdefault(provider.lower(), set()).add(model_id)

    passed.sort(key=lambda p: (-p[1].model.strength, -p[1].good, p[1].seconds))
    for c, row in passed[:MOST_A_WEEK]:
        out.added.append(row)
        data = history.add_sitting(data, c.tier.name, day, results[c.tier.name])
        key = model_key(c.model.provider, c.model.model)
        offered = {**data["offered"], key: c.model.strength}
        data = {**data, "offered": offered}
    out.waiting = [c.tier.name for c, _ in passed[MOST_A_WEEK:]]
    out.data = {**data, "seen": {k: sorted(v) for k, v in seen.items()}}
    return out


def better_strengths(
    added: Iterable[AddedModel], offered: dict, strength_of: Callable[..., Strength]
) -> tuple[list[AddedModel], list[tuple[AddedModel, AddedModel]]]:
    """(all added models, the pairs that changed): a guess is replaced as soon as the
    family is known or measured. A strength that a person wrote in the file stays."""
    lines, changed = [], []
    for old in added:
        written = offered.get(model_key(old.provider, old.model))
        new = old
        if old.confidence == "low" and written == old.strength:
            s = strength_of(old.model, effort=effort_of(tiers_of(old)[0]))
            if s.confidence != "low" or re.match("we know", s.source):
                new = dataclasses.replace(
                    old,
                    family=s.family,
                    strength=s.value,
                    confidence=s.confidence,
                    strength_from=s.source,
                )
        lines.append(new)
        if new.strength != old.strength:
            changed.append((old, new))
    return lines, changed


def better_limits(
    added: Iterable[AddedModel], reports: Iterable[Report]
) -> tuple[list[AddedModel], list[tuple[AddedModel, AddedModel]]]:
    """(all added models, the pairs that changed): a guessed size is replaced as soon as
    the list states it. A number that is not our guess was written by a person: it
    stays."""
    lists = {r.provider: r for r in reports if r.ids is not None}
    lines, changed = [], []
    for old in added:
        new, today = old, lists.get(old.provider)
        if old.limits == SAFE_GUESS and today and old.model in today.ids:
            context, output, words = _limits_here(old.provider, old.model, today.facts)
            if words != SAFE_GUESS:
                if old.context_window != SAFE_CONTEXT:
                    context = old.context_window
                if old.max_output_tokens != min(SAFE_OUTPUT, old.context_window):
                    output = old.max_output_tokens
                new, _ = _as_built(
                    dataclasses.replace(
                        old,
                        context_window=context,
                        max_output_tokens=min(output, context),
                        limits=words,
                    )
                )
        lines.append(new)
        if new != old:
            changed.append((old, new))
    return lines, changed
