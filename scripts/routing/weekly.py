"""The weekly model update: lists -> test calls -> new files -> the pull request text.

    python -m scripts.routing.weekly            a dry run: the repository is not touched
    python -m scripts.routing.weekly --apply    also writes the files of the repository

SPENDS QUOTA: about one short call for each live model, five for a model that is new,
not trusted or came back and for the strong Gemini models, each call on another Google
key, and three for each decision model, and about 170 small ones for each that works
(job_check.py). Hard end after 50 minutes (calls.py). It needs
no git and no GitHub: publish.py does that part, in a step of its own that holds no
model keys.

It writes to artifacts/routing-bench/weekly/:

    state.py, ratings.py, model_history.json   the new files (--apply copies them),
    added_models.jsonl, strengths.jsonl,       see job_files.py
    decision_models.jsonl, decision_jobs.jsonl, refused_models.txt
    pull_request.md                            what a person reads
    result.json                                {"change": ..., "warnings": [...]}

LATER, in slice 13 (D185): the accuracy test of new models on every task
(bench_tasks.py), which proposes accuracy.py the way write_ratings proposes ratings.py.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import date
from functools import partial
from pathlib import Path

from labpilot.llm import registry as R
from labpilot.llm.decisions import jobs as decision_jobs
from labpilot.llm.decisions import models as decision_models
from labpilot.llm.ratings import ALL
from labpilot.llm.registry import added, order, state
from scripts.routing import (
    compare_routes,
    daily_limits,
    decision_check,
    history,
    job_check,
    names,
    new_models,
    refused,
    scores,
    strength,
    write_ratings,
)
from scripts.routing._common import BENCH, check_network, load_env, today
from scripts.routing.calls import Run, provider_key
from scripts.routing.decisions import (
    LIMITS,
    STRENGTH,
    Decision,
    Row,
    decide,
    new_state,
    plan,
    short,
)
from scripts.routing.free_lists import read_all
from scripts.routing.job_files import (
    FILES,
    STATE,
    Files,
    files_here,
    files_of_branch,
    remember_deleted,
)
from scripts.routing.report import Week, clean, pull_request_text, speed_changes
from scripts.routing.speed_check import Log, is_scarce, log_of

OUT = BENCH / "weekly"


# --------------------------------------------------------------------- the steps


def has_change(week: Week, old: dict, new: dict) -> bool:
    """Is there something for a person to merge? New sittings alone are not."""
    return bool(
        week.decision.changes_state
        or week.news.added
        or week.news.first_time
        or week.strengths_changed
        or week.limits_changed
        or week.outcome.changed
        or week.jobs.changed
        or any(old.get(name) != row for name, row in new.items())
    )


def states_after(decision: Decision) -> tuple[dict[str, str], dict[str, str]]:
    """(DEAD, NOT_TRUSTED) of state.py with the changes."""
    dead = {**state.DEAD, **decision.to_dead}
    flaky = {**state.NOT_TRUSTED, **decision.to_not_trusted}
    for name in [*decision.to_not_trusted, *decision.to_live]:
        dead.pop(name, None)
    for name in [*decision.to_dead, *decision.to_trusted, *decision.to_live]:
        flaky.pop(name, None)
    return dead, flaky


def write_out(week: Week, day: str) -> dict:
    """The new files and the text, in OUT. Returns result.json."""
    OUT.mkdir(parents=True, exist_ok=True)
    decision, files = week.decision, week.files
    dead, flaky = states_after(decision)
    chain, not_trusted, known_dead = order.chain_of(files.added, flaky, dead)
    corrected = {f: row["strength"] for f, row in files.strengths.items()}
    table = write_ratings.rows(
        chain,
        set(known_dead),
        files.data,
        ALL,
        added=files.added,
        corrected=corrected,
    )
    routes = compare_routes.changes(table, set(known_dead), set(not_trusted), chain)
    result = {
        "change": has_change(week, ALL, table),
        "warnings": [clean(w, 500) for w in decision.warnings],
    }
    strengths = "".join(json.dumps(row) + "\n" for row in files.strengths.values())
    texts = {
        "state.py": new_state(STATE.read_text(encoding="utf-8"), decision),
        "model_history.json": history.as_text(files.data),
        "added_models.jsonl": added.as_text(files.added),
        "strengths.jsonl": strengths,
        "decision_models.jsonl": decision_models.as_text(files.decisions),
        "decision_jobs.jsonl": decision_jobs.as_text(files.seats),
        "refused_models.txt": refused.as_text(files.refused),
        "pull_request.md": pull_request_text(
            week, speed_changes(ALL, table), routes, day
        ),
        "result.json": json.dumps(result, indent=1),
    }
    for name, text in texts.items():
        (OUT / name).write_text(text, encoding="utf-8", newline="\n")
    write_ratings.write(OUT / "ratings.py", table)
    return result


def apply() -> None:
    for name, target in FILES.items():
        shutil.copyfile(OUT / name, target)


def correct_strengths(week: Week, found: scores.Scores | None, chain, dead, day: str):
    """The strengths that are only a guess (confidence "low"), from their scores. A line
    that a person changed, or deleted, stays as it is. One number for a family: its
    tiers can differ (another build), and the first name with a number decides."""
    files, offered = week.files, dict(week.files.data["offered"])
    decided: set[str] = set()
    for t in sorted(chain, key=lambda t: t.name) if found else ():
        by_hand = names.family_of(t.name, {})
        if by_hand is None or by_hand[2] != "low" or t.name in dead:
            continue
        family, guess, _ = by_hand
        key = refused.strength_key(family)
        line = files.strengths.get(family)
        now = line["strength"] if line else guess
        by_person = line is not None and offered.get(key) != now
        value = found.strength_of(t.model, scores.effort_of(t))
        if value is None or family in decided:
            continue
        decided.add(family)
        if value == now or by_person or key in files.refused:
            continue
        files.strengths[family] = {
            "family": family,
            "strength": value,
            "from": scores.SOURCE,
            "day": day,
        }
        offered[key] = value
        week.strengths_changed = True
        why = f"{now} to {value}: {scores.SOURCE}"
        week.decision.rows.append(Row(STRENGTH, family, "", why))
    files.data = {**files.data, "offered": offered}


def _strength_rule(found: scores.Scores | None, files: Files):
    corrected = {f: row["strength"] for f, row in files.strengths.items()}
    return partial(strength.strength_of, scores=found, corrected=corrected)


def correct_added(week: Week, found: scores.Scores | None) -> None:
    """The guessed strengths of the models that the job added before."""
    files = week.files
    offered = files.data["offered"]
    rule = _strength_rule(found, files)
    lines, changed = new_models.better_strengths(files.added, offered, rule)
    files.added = tuple(lines)
    for old, new in changed:
        why = f"{old.strength} to {new.strength}: {new.strength_from}"
        week.decision.rows.append(Row(STRENGTH, new.name, "", why))
        week.strengths_changed = True
        key = refused.model_key(new.provider, new.model)
        offered = {**offered, key: new.strength}
    files.data = {**files.data, "offered": offered}


def correct_limits(week: Week, reports) -> None:
    """The guessed sizes of the models that the job added before."""
    files = week.files
    lines, changed = new_models.better_limits(files.added, reports)
    files.added = tuple(lines)
    for old, new in changed:
        why = (
            f"{old.context_window:,} to {new.context_window:,} tokens in, "
            f"{old.max_output_tokens:,} to {new.max_output_tokens:,} out: {new.limits}"
        )
        week.decision.rows.append(Row(LIMITS, new.name, "", why))
        week.limits_changed = True


def correct_daily(week: Week, reports, chain) -> None:
    """How often a model can be asked, for each provider that states it."""
    files = week.files
    ours = [(provider_key(t), t.model) for t in chain]
    ours += [(m.provider, m.model) for m in files.added]
    files.data, changed = daily_limits.remember(files.data, reports, ours)
    for (provider, words), ids in changed.items():
        why = f"calls a day, {words}: {', '.join(ids)}"
        week.decision.rows.append(Row(LIMITS, f"{len(ids)} models", provider, why))


def score_warning(found: scores.Scores | None, why: str) -> list[str]:
    """What a person has to know. No key is no fault: the job works without it."""
    if found is None:
        if scores.KEY in why:
            return []
        return [
            f"Artificial Analysis could not be read: {why}. New strengths are guesses."
        ]
    if not found.usable:
        return [
            f"Artificial Analysis has a new version of its index ({found.version}, our "
            f"borders are for {scores.BORDERS_FOR}). No strength was taken from it. A "
            "person has to set BORDERS in scripts/routing/scores.py again."
        ]
    return []


def run_week(
    reports,
    files: Files,
    day: str,
    *,
    ask,
    ask_decisions,
    ask_jobs=lambda models: {},
    found_scores: scores.Scores | None = None,
    why_no_scores: str = scores.KEY,
    refused_now: list[str] | None = None,
) -> Week:
    """All the decisions of one week. `ask` takes the jobs and gives their results, and
    `ask_decisions` and `ask_jobs` the same for decision models, so a test needs no
    network."""
    turn = date.fromisoformat(day).toordinal() // 7
    week = Week(Decision(), files, refused_now=refused_now or [])
    correct_strengths(week, found_scores, R.CHAIN, R.KNOWN_DEAD, day)
    correct_added(week, found_scores)
    correct_limits(week, reports)
    week.skipped = {r.provider: r.skipped for r in reports if r.skipped}
    first = week.decision.rows

    rule = _strength_rule(found_scores, files)
    found = new_models.find(reports, R.CHAIN, files.refused, rule, files.data, day)
    have = plan(
        reports,
        R.CHAIN,
        R.KNOWN_DEAD,
        R.NOT_TRUSTED,
        files.data,
        is_scarce=is_scarce,
        turn=turn,
    )
    results = ask([*have, *new_models.jobs(found, turn)])
    week.decision = decide(
        reports,
        results,
        R.CHAIN,
        R.KNOWN_DEAD,
        R.NOT_TRUSTED,
        files.data,
        day,
        is_scarce=is_scarce,
    )
    week.decision.rows += first
    week.decision.warnings += score_warning(found_scores, why_no_scores)
    if found.strange:
        names_ = ", ".join(found.strange)
        week.decision.warnings.append(f"ids with strange characters: {names_}")
    week.weak = found.weak
    week.news = new_models.decide(found, results, week.decision.data, day, short)
    files.data = week.news.data
    files.added = (*files.added, *(a.model for a in week.news.added))
    # A line from the time before the model was deleted must not make it dead again.
    old_lines = {**state.DEAD, **state.NOT_TRUSTED}
    again = [a.model.name for a in week.news.added if a.model.name in old_lines]
    week.decision.to_live += again

    asked = ask_decisions(
        decision_check.to_ask(reports, files.refused, files.decisions), turn
    )
    week.outcome = decision_check.conclude(
        reports, asked, files.data, day, files.refused, files.decisions
    )
    files.data, files.decisions = week.outcome.data, week.outcome.models

    correct_daily(week, reports, R.CHAIN)

    said = ask_jobs(decision_models.working(files.decisions))
    week.jobs = job_check.conclude(
        said, files.decisions, day, files.seats, files.refused
    )
    files.seats = week.jobs.seats
    offered = {**files.data["offered"], **dict.fromkeys(week.jobs.added, 1)}
    files.data = {**files.data, "offered": offered}
    return week


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="write the repository files")
    ap.add_argument(
        "--branch-files",
        type=Path,
        help="a folder with the data files of the job's own branch, if there is one",
    )
    args = ap.parse_args()
    load_env()

    day = today()
    # Only said, never a reason to stop: a broken connection is UNKNOWN everywhere.
    check_network(required=False)
    files = files_here()
    branch = files_of_branch(args.branch_files) if args.branch_files else None
    refused_now = remember_deleted(files, branch)
    if branch:
        files.data = history.merge(files.data, branch.data)
    reports = read_all(R.CHAIN, R.KNOWN_DEAD)
    for r in reports:
        print(f"{r.provider:13s} {'UNKNOWN ' + r.why if r.ids is None else len(r.ids)}")
    found_scores, why = scores.read()
    print(f"scores: {why or 'read'}")
    log = Log(log_of(day))

    def ask(jobs):
        print(f"{len(jobs)} models to ask")
        return Run(record=log.record, known=log.known).go(jobs)

    week = run_week(
        reports,
        files,
        day,
        ask=ask,
        ask_decisions=lambda models, turn: decision_check.ask_all(models, turn=turn),
        ask_jobs=lambda models: job_check.ask_all(
            [m for m in models if decision_check.has_key(m)], job_check.load()
        ),
        found_scores=found_scores,
        why_no_scores=why,
        refused_now=refused_now,
    )
    result = write_out(week, day)
    if args.apply:
        apply()
    print((OUT / "pull_request.md").read_text(encoding="utf-8"))
    print(f"change: {result['change']}, warnings: {len(result['warnings'])}")
    print("files written" if args.apply else f"DRY RUN: only {OUT} was written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
