"""The text of the pull request. A person must be able to read it in one minute.

The texts of a provider go into a public page here, so each one is cleaned first.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from labpilot.llm.ratings import Rating
from labpilot.llm.registry import added
from scripts.routing import decision_check, job_check, new_models, scores
from scripts.routing._common import LLM
from scripts.routing.decisions import (
    ADDED,
    BACK,
    LIMITS,
    NOT_KNOWN,
    NOT_TRUSTED,
    REMOVED,
    STRENGTH,
    TOO_WEAK,
    TRUSTED,
    Decision,
    Row,
)
from scripts.routing.job_files import Files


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


LABELS = {
    ADDED: "a new free model that passed its test; LabPilot uses it after the merge",
    REMOVED: "its provider does not offer it any more; LabPilot stops asking it",
    BACK: "it works now (4 good calls of 5 or more); LabPilot uses it again",
    TRUSTED: "it worked in 2 of 3 weeks; it takes its normal place",
    NOT_TRUSTED: "it failed in 2 of 3 weeks (strong Gemini 3 of 4); it is asked late",
    STRENGTH: "our number for it (1 weak, 5 strong) was a guess and is better now",
    LIMITS: "how much it reads and writes, or how often it can be asked, is known now",
    NOT_KNOWN: "we could not find out; nothing was changed",
    TOO_WEAK: "new and free, but below strength 3: not tested and not added",
}
CREDIT = (
    'Strengths marked "based on Artificial Analysis" are our own numbers from 1 to 5, '
    "made from the data of [Artificial Analysis](https://artificialanalysis.ai). "
    "Artificial Analysis did not make or endorse them."
)


@dataclass(slots=True)
class Week:
    """Everything that follows from one run."""

    decision: Decision
    files: Files
    news: new_models.News = field(default_factory=new_models.News)
    weak: list[str] = field(default_factory=list)
    refused_now: list[str] = field(default_factory=list)
    outcome: decision_check.Outcome = field(default_factory=decision_check.Outcome)
    jobs: job_check.Outcome = field(default_factory=job_check.Outcome)
    strengths_changed: bool = False
    limits_changed: bool = False
    # provider -> {a free id that a rule of names.py leaves out: why}
    skipped: dict[str, dict[str, str]] = field(default_factory=dict)


def speed_changes(old: dict[str, Rating], new: dict[str, Rating]) -> list[str]:
    lines = []
    for name, row in new.items():
        before = old.get(name)
        if before is None or before.seconds == row.seconds:
            continue
        lines.append(f"- {name}: {before.seconds:g} s -> {row.seconds:g} s")
    return lines


def _table(head: tuple[str, ...], rows: list[tuple[str, ...]]) -> list[str]:
    return [
        "| " + " | ".join(head) + " |",
        "|" + "---|" * len(head),
        *("| " + " | ".join(clean(c, 1500) for c in row) + " |" for row in rows),
        "",
    ]


def added_text(rows: list[new_models.Added]) -> list[str]:
    """One row for each added model, and how to refuse one."""
    if not rows:
        return []
    cells = [
        (
            r.model.model,
            added.SHOWN[r.model.provider],
            f"{r.model.strength}: {r.model.strength_from}",
            f"{r.model.context_window:,} in, {r.model.max_output_tokens:,} out "
            f"({r.model.limits})",
            f"{r.good} of {r.calls}",
            f"{r.seconds:g}",
        )
        for r in rows
    ]
    head = ("new model", "provider", "strength", "limits", "good calls", "seconds")
    file = added.FILE.relative_to(LLM.parents[1]).as_posix()
    return [
        f"### {ADDED}: {len(rows)}",
        "",
        *_table(head, cells),
        f"**You do not want one of them?** Open *Files changed* -> `{file}` -> the "
        "three dots -> *Edit file* -> delete its line -> *Commit changes*. Then merge. "
        "The job never adds that model again.",
        "",
    ]


def news_rows(week: Week) -> list[Row]:
    """The new models that are not added, one line for each provider."""
    rows = []
    for provider, found in week.news.failed.items():
        why = f"new, but not added; tested again next week: {', '.join(found)}"
        rows.append(Row(NOT_KNOWN, f"{len(found)} new", provider, why))
    for provider, found in week.news.shown.items():
        why = f"new; too few calls a day for a test, so YOU decide: {', '.join(found)}"
        rows.append(Row(NOT_KNOWN, f"{len(found)} new", provider, why))
    if week.news.waiting:
        names = ", ".join(week.news.waiting)
        why = f"they passed the test and wait for next week: {names}"
        most = f"more than {new_models.MOST_A_WEEK} new"
        rows.append(Row(NOT_KNOWN, most, "", why))
    if week.weak:
        why = f"too weak: {', '.join(week.weak)}"
        rows.append(Row(TOO_WEAK, f"{len(week.weak)} new", "", why))
    return rows


def joined(rows: list[Row]) -> list[Row]:
    """The UNKNOWN models of one provider with one reason are one line: a person can do
    nothing with seven equal ones."""
    groups: dict[tuple, list[Row]] = {}
    for row in rows:
        alone = row.label != NOT_KNOWN
        key = (row.label, row.provider, row.reason, row.model if alone else "")
        groups.setdefault(key, []).append(row)
    out = []
    for same in groups.values():
        first = same[0]
        if len(same) > 1:
            names = ", ".join(r.model.split(" (")[0] for r in same)
            tests = "; ".join(dict.fromkeys(r.test for r in same if r.test))
            why = f"{first.reason}: {names}"
            first = Row(first.label, f"{len(same)} models", first.provider, why, tests)
        out.append(first)
    return out


def decision_text(outcome: decision_check.Outcome) -> list[str]:
    if not outcome.rows:
        return []
    cells = [
        (f"{r.label} {r.name}".strip(), r.works, r.seconds, r.why) for r in outcome.rows
    ]
    return [
        "### Decision models",
        "",
        "They write no text: they give a probability for each answer of a fixed list. "
        "They have their own list and are in no route.",
        "",
        *_table(("model", "does it work?", "seconds", "what changed"), cells),
    ]


def jobs_text(outcome: job_check.Outcome) -> list[str]:
    if not outcome.notes:
        return []
    return [
        "### Who does which small job",
        "",
        "Each working decision model answered 243 small questions with known answers. "
        "The app asks the models of a job in this order (decision_jobs.jsonl).",
        "",
        *(f"- {clean(note, 500)}" for note in outcome.notes),
        "",
    ]


def skipped_text(skipped: dict[str, dict[str, str]]) -> list[str]:
    """Every free id that no test and no route sees, and why. A person can find a wrong
    rule only when the text shows what the rules leave out (D240)."""
    groups: dict[str, list[str]] = {}
    for provider, ids in sorted(skipped.items()):
        shown = added.SHOWN.get(provider, provider.capitalize())
        for model_id, why in sorted(ids.items()):
            groups.setdefault(why, []).append(f"{model_id} ({shown})")
    if not groups:
        return []
    return [
        "",
        f"### Free ids that a rule leaves out: {sum(map(len, groups.values()))}",
        "",
        "They are not tested and not used. Is one of them wrong? Then its rule in "
        "`scripts/routing/names.py` has to change.",
        "",
        "<details><summary>Show them</summary>",
        "",
        *(
            f"- **{clean(why)}** ({len(ids)}): {clean(', '.join(ids), 3000)}"
            for why, ids in sorted(groups.items(), key=lambda g: -len(g[1]))
        ),
        "",
        "</details>",
    ]


def pull_request_text(
    week: Week, speeds: list[str], routes: list[str], day: str
) -> str:
    decision = week.decision
    rows = joined([*decision.rows, *news_rows(week)])
    used = {row.label for row in rows} | ({ADDED} if week.news.added else set())
    lines = [f"## Models, week of {day}", ""]
    for warning in decision.warnings:
        lines += [f"> **WARNING.** {clean(warning, 500)}", ""]
    lines += [
        "**What to do:** read the tables. If they are right, merge. If one line of the "
        "second table is wrong, change that ONE line in "
        "`labpilot/llm/registry/state.py` on this branch, then merge. If you close "
        "this pull request, nothing changes.",
        "",
        *added_text(week.news.added),
        "### Models that we have, and the rest",
        "",
        "| | model | provider | why | test today |",
        "|---|---|---|---|---|",
    ]
    labels = list(LABELS)
    for row in sorted(rows, key=lambda r: labels.index(r.label)):
        cells = (row.model, row.provider, row.reason, row.test)
        lines.append(
            f"| **{row.label}** | " + " | ".join(clean(c, 1500) for c in cells) + " |"
        )
    if not rows:
        lines.append("| | | | nothing to say | |")
    lines += ["", *decision_text(week.outcome), *jobs_text(week.jobs)]
    lines += ["What the words mean:", ""]
    lines += [f"- **{k}**: {text}" for k, text in LABELS.items() if k in used]
    if week.refused_now:
        names_ = ", ".join(clean(k) for k in week.refused_now)
        lines += [
            "",
            f"You deleted these, so they never come back: {names_}. To allow one "
            "again, delete its line in `scripts/routing/refused_models.txt`.",
        ]
    lines += ["", "### The first 3 models of each task", ""]
    # "@cf/..." is the id of a model at Cloudflare, but GitHub would call a person.
    lines += [x.replace("@", "") for x in routes] or [
        "No task changes in its first 3 models."
    ]
    if speeds:
        speeds = [x.replace("@", "") for x in speeds]
        lines += ["", "### Speeds that clearly changed", "", *speeds]
    lines += skipped_text(week.skipped)
    if scores.SOURCE in "\n".join(lines):
        lines += ["", CREDIT]
    return "\n".join(lines) + "\n"
