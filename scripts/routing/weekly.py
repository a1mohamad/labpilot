"""The weekly model update: lists -> test calls -> new files -> the pull request text.

    python -m scripts.routing.weekly            a dry run: the repository is not touched
    python -m scripts.routing.weekly --apply    also writes the files of the repository

SPENDS QUOTA: about one short call for each live model, five for a model that is not
trusted or came back and for the strong Gemini models, each call on another Google
key. Hard end after 50 minutes (calls.py). It needs no git and no GitHub: publish.py
does that part, in a step of its own that holds no model keys.

It writes to artifacts/routing-bench/weekly/:

    state.py, ratings.py, model_history.json   the new files (--apply copies them)
    pull_request.md                            what a person reads
    result.json                                {"change": ..., "warnings": [...]}

LATER, in slice 13 (D185), two steps come between the calls and the files:
  * the Artificial Analysis score of each new family (D118, D119), one request;
  * the accuracy test of new models on every task (bench.py, analyze_bench.py), which
    proposes accuracy.py the way write_ratings proposes ratings.py.
Until then the strength of a new model and its limits need a person.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from datetime import date
from pathlib import Path

from labpilot.llm import registry as R
from labpilot.llm.ratings import ALL, Rating
from labpilot.llm.registry import state
from scripts.routing import compare_routes, history, write_ratings
from scripts.routing._common import BENCH, LLM, check_network, load_env, today
from scripts.routing.calls import Run
from scripts.routing.decisions import (
    BACK,
    NEW,
    NOT_KNOWN,
    NOT_TRUSTED,
    REMOVED,
    TRUSTED,
    Decision,
    decide,
    new_state,
    plan,
)
from scripts.routing.free_lists import read_all
from scripts.routing.speed_check import Log, is_scarce, log_of

OUT = BENCH / "weekly"
STATE = LLM / "registry" / "state.py"
RATINGS = LLM / "ratings.py"


# ------------------------------------------------------------- text of a provider


def secrets() -> list[str]:
    """Every key we hold: a provider may repeat one in its error text."""
    names = ("KEY", "SECRET", "TOKEN", "ACCOUNT_ID", "DATABASE_URL")
    values = [v for k, v in os.environ.items() if any(n in k for n in names)]
    return sorted({v.strip() for v in values if len(v.strip()) >= 8}, key=len)[::-1]


def clean(text: str, limit: int = 200) -> str:
    """A text from outside, safe in a table of a pull request: no key of ours, no
    link, no mention, no HTML, no broken table."""
    for secret in secrets():
        text = text.replace(secret, "***")
    text = re.sub(r"https?://", "", text)
    text = re.sub(r"[^\w\s.,:;()'%/+=~?-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()[:limit]


# ------------------------------------------------------------------ what changed

LABELS = {
    REMOVED: "its provider does not offer it any more; LabPilot stops asking it",
    BACK: "it works now (4 good calls of 5 or more); LabPilot uses it again",
    TRUSTED: "it worked in 2 of 3 weeks; it takes its normal place",
    NOT_TRUSTED: "it failed in 2 of 3 weeks (strong Gemini 3 of 4); it is asked late",
    NEW: "a new free model; nothing is added, YOU decide",
    NOT_KNOWN: "we could not find out; nothing was changed",
}


def speed_changes(old: dict[str, Rating], new: dict[str, Rating]) -> list[str]:
    lines = []
    for name, row in new.items():
        before = old.get(name)
        if before is None or before.seconds == row.seconds:
            continue
        lines.append(f"- {name}: {before.seconds:g} s -> {row.seconds:g} s")
    return lines


def has_change(decision: Decision, old: dict, new: dict) -> bool:
    """Is there something for a person to merge? New sittings alone are not."""
    return (
        decision.changes_state
        or decision.new_ids
        or any(old.get(name) != row for name, row in new.items())
    )


def pull_request_text(
    decision: Decision, speeds: list[str], routes: list[str], day: str
) -> str:
    counts = {label: 0 for label in LABELS}
    for row in decision.rows:
        counts[row.label] += 1
    lines = [f"## Models, week of {day}", ""]
    for warning in decision.warnings:
        lines += [f"> **WARNING.** {clean(warning, 500)}", ""]
    lines += [
        "**What to do:** read the table. If it is right, merge. If one line is wrong, "
        "change that ONE line in `labpilot/llm/registry/state.py` on this branch, then "
        "merge. If you close this pull request, nothing changes.",
        "",
        "| | model | provider | why | test today |",
        "|---|---|---|---|---|",
    ]
    order = list(LABELS)
    for row in sorted(decision.rows, key=lambda r: order.index(r.label)):
        cells = (row.model, row.provider, row.reason, row.test)
        lines.append(
            f"| **{row.label}** | " + " | ".join(clean(c, 600) for c in cells) + " |"
        )
    if not decision.rows:
        lines.append("| | | | nothing to say | |")
    lines += ["", "What the words mean:", ""]
    lines += [f"- **{k}**: {text}" for k, text in LABELS.items() if counts[k]]
    if counts[NEW]:
        lines += [
            "",
            "To add a new model: a tier in `labpilot/llm/registry/`, its place in "
            "`order.py`, its lines in `scripts/routing/names.py`, and its limits read "
            "on the page of its provider. It is shown here only once.",
        ]
    lines += ["", "### The first 3 models of each task", ""]
    lines += routes or ["No task changes in its first 3 models."]
    if speeds:
        lines += ["", "### Speeds that clearly changed", "", *speeds]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------- the steps


def state_after(decision: Decision) -> tuple[set[str], set[str]]:
    """(dead, not trusted) with the changes, as tier names on every Google key."""
    dead = {**state.DEAD, **decision.to_dead}
    flaky = {**state.NOT_TRUSTED, **decision.to_not_trusted}
    for name in [*decision.to_not_trusted, *decision.to_live]:
        dead.pop(name, None)
    for name in [*decision.to_dead, *decision.to_trusted]:
        flaky.pop(name, None)
    names = [(t.name, state.model_name(t.name)) for t in R.CHAIN]
    return {n for n, m in names if m in dead}, {n for n, m in names if m in flaky}


def write_out(decision: Decision, day: str) -> dict:
    """The new files and the text, in OUT. Returns result.json."""
    OUT.mkdir(parents=True, exist_ok=True)
    dead, flaky = state_after(decision)
    table = write_ratings.rows(R.CHAIN, dead, decision.data, ALL)
    routes = compare_routes.changes(table, dead, flaky)
    result = {
        "change": has_change(decision, ALL, table),
        "warnings": [clean(w, 500) for w in decision.warnings],
    }
    text = new_state(STATE.read_text(encoding="utf-8"), decision)
    (OUT / "state.py").write_text(text, encoding="utf-8", newline="\n")
    write_ratings.write(OUT / "ratings.py", table)
    history.save(decision.data, OUT / "model_history.json")
    (OUT / "pull_request.md").write_text(
        pull_request_text(decision, speed_changes(ALL, table), routes, day),
        encoding="utf-8",
        newline="\n",
    )
    (OUT / "result.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    return result


def apply() -> None:
    shutil.copyfile(OUT / "state.py", STATE)
    shutil.copyfile(OUT / "ratings.py", RATINGS)
    shutil.copyfile(OUT / "model_history.json", history.FILE)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="write the repository files")
    ap.add_argument(
        "--also-history",
        type=Path,
        help="the model_history.json of the job's own branch, if there is one",
    )
    args = ap.parse_args()
    load_env()

    day = today()
    # Only said, never a reason to stop: a broken connection is UNKNOWN everywhere.
    check_network(required=False)
    data = history.load()
    if args.also_history and args.also_history.exists():
        try:
            data = history.merge(data, history.load(args.also_history))
        except ValueError:
            print("the other history could not be read; going on without it")
    reports = read_all(R.CHAIN, R.KNOWN_DEAD)
    for r in reports:
        print(f"{r.provider:13s} {'UNKNOWN ' + r.why if r.ids is None else len(r.ids)}")
    jobs = plan(
        reports,
        R.CHAIN,
        R.KNOWN_DEAD,
        R.NOT_TRUSTED,
        data,
        is_scarce=is_scarce,
        turn=date.fromisoformat(day).toordinal() // 7,
    )
    print(f"{len(jobs)} models to ask")
    log = Log(log_of(day))
    results = Run(record=log.record, known=log.known).go(jobs)
    decision = decide(
        reports,
        results,
        R.CHAIN,
        R.KNOWN_DEAD,
        R.NOT_TRUSTED,
        data,
        day,
        is_scarce=is_scarce,
    )
    result = write_out(decision, day)
    if args.apply:
        apply()
    print((OUT / "pull_request.md").read_text(encoding="utf-8"))
    print(f"change: {result['change']}, warnings: {len(result['warnings'])}")
    print("files written" if args.apply else f"DRY RUN: only {OUT} was written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
