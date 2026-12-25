"""How well does ONE model do ONE task? The small direct test of D184.

    python -m scripts.routing.bench_tasks run <cases> "<tier name>" ["<tier name>" ...]
    python -m scripts.routing.bench_tasks report <cases>

Every tier is called DIRECTLY and ALONE (a chain of one tier, no fallback), so the
result belongs to the model that is named. All of them get the same cases. Tiers of one
provider run after each other, different providers at the same time.

`<cases>` is a folder with one JSON file for each task: a list of cases
    {"case", "prompt", "tool", "want": [[pattern, ...], ...], "never": [pattern, ...],
     "truth": ["real" or "not", ...]}
`want`: each group is one point of the key, and one of its patterns must be found.
`never`: something that is not true; each hit is one INVENTED finding. A finding of a
tool counts only when the line that it quotes stands in the prompt. The prompts are real
ones of the development pairs; the key only scores, it is never in a prompt.

Every result is saved at once in <cases>/runs.jsonl, so a run can be stopped and goes on
later. A call that failed (network, quota, a busy server) is no result, never a 0. The
report prints the rows for labpilot/llm/accuracy.py: (accuracy, median seconds, cases).
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import threading
import time
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from labpilot.agent.bug_check_schema import read_verdicts
from labpilot.llm import CHAIN, LLMClient, Tool
from labpilot.llm.ratings import RATINGS
from labpilot.llm.routes import TASKS
from scripts.routing._common import load_env

RUNS = "runs.jsonl"
# In a test the limits may be about two times longer, not more.
SLOWER = 1.5
# A tier that fails this many times in a row is cut.
GIVE_UP_AFTER = 3
# How long to wait when our own client skips a resting tier, and how many times.
SKIP_WAIT = 20.0
SKIPS_WAITED = 6
# LiteRouter wants about 4 s between two calls of its account.
REST = {"literouter": 4.5}
# What one invented finding costs, against a share of the points that were found.
INVENTED_COSTS = 0.25
# An answer: the points it names, and the citations that really stand in the parts.
POINTS_SHARE = 0.7

_CITED = re.compile(r'\[[AB]-\d+ "(.+?)"\]')


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _in_prompt(line: Any, prompt: str) -> bool:
    return isinstance(line, str) and len(line.strip()) > 2 and _flat(line) in prompt


def proven_items(arguments: Mapping[str, Any], prompt: str) -> list[str]:
    """The findings of a tool answer as texts, those with a real quote only."""
    held = _flat(prompt)
    found = []
    for item in arguments.get("differences") or arguments.get("suspects") or []:
        quotes = [item.get(name) for name in ("a_line", "b_line", "line")]
        if any(_in_prompt(quote, held) for quote in quotes):
            found.append(json.dumps(item, ensure_ascii=False))
    return found


def _hit(patterns: Sequence[str], texts: Sequence[str]) -> bool:
    return any(re.search(p, text, re.IGNORECASE) for p in patterns for text in texts)


def score(case: Mapping[str, Any], text: str, arguments: Any) -> tuple[float, int]:
    """(accuracy 0..1, invented findings) of one answer."""
    if case.get("truth"):
        # Read as the product reads them: a judge without a verdict is an error.
        votes = read_verdicts(arguments, len(case["truth"]))
        said = [votes.get(n, ("",))[0] == "real" for n in range(len(case["truth"]))]
        true = [label == "real" for label in case["truth"]]
        right = sum(one == other for one, other in zip(said, true, strict=True))
        wrong = sum(one and not other for one, other in zip(said, true, strict=True))
        return right / len(true), wrong
    if case.get("tool") in ("list_differences", "list_suspects"):
        texts = proven_items(arguments, case["prompt"])
    else:
        texts = [json.dumps(arguments, ensure_ascii=False) if arguments else text]
    want, never = case.get("want", []), case.get("never", [])
    found = sum(_hit(group, texts) for group in want) / len(want) if want else 1.0
    invented = sum(_hit([pattern], texts) for pattern in never)
    if not case.get("tool") and case.get("cites"):
        held = _flat(case["prompt"])
        quotes = _CITED.findall(text)
        real = sum(_in_prompt(quote, held) for quote in quotes)
        cited = real / len(quotes) if quotes else 0.0
        found = POINTS_SHARE * found + (1 - POINTS_SHARE) * cited
    return max(0.0, found - INVENTED_COSTS * invented), invented


def ask_when_free(tier, task: str, case: Mapping[str, Any]) -> dict[str, Any]:
    """One case for one tier. Our own client may skip the tier without a call, because
    it rests after a failure or its minute is full: that is no try of the model."""
    for _ in range(SKIPS_WAITED):
        row = ask(tier, task, case)
        if row["ok"] or row["seconds"] >= 1 or "skipped" not in row["error"]:
            break
        time.sleep(SKIP_WAIT)
    return row


def ask(tier, task: str, case: Mapping[str, Any]) -> dict[str, Any]:
    """One case for one tier, as a row of the log."""
    rule = TASKS[task]
    tool = Tool(**case["schema"]) if case.get("schema") else None
    row = {"task": task, "case": case["case"], "tier": tier.name, "ok": False}
    begin = time.monotonic()
    try:
        client = LLMClient(
            chain=(tier,),
            call_stop=rule.stop * SLOWER,
            total_budget=rule.stop * SLOWER,
        )
        limit = min(rule.max_tokens, tier.max_output_tokens)
        got = client.generate(case["prompt"], max_tokens=limit, tool=tool)
        accuracy, invented = score(case, got.text, got.arguments or {})
        row |= {"ok": True, "model": got.model, "accuracy": round(accuracy, 3)}
        row |= {"invented": invented, "text": got.text, "arguments": got.arguments}
    except Exception as exc:  # a test script: every failure is a line of its log
        row["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
    return row | {"seconds": round(time.monotonic() - begin, 1)}


def read_cases(folder: Path) -> dict[str, list[dict[str, Any]]]:
    files = sorted(folder.glob("*.json"))
    return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in files}


def read_runs(folder: Path) -> list[dict[str, Any]]:
    log = folder / RUNS
    lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return [json.loads(line) for line in lines]


def run(folder: Path, names: Sequence[str]) -> None:
    tiers = {tier.name: tier for tier in CHAIN}
    unknown = [name for name in names if name not in tiers]
    if unknown:
        sys.exit(f"no such tier: {unknown}")
    cases, lock = read_cases(folder), threading.Lock()
    done = {(r["tier"], r["task"], r["case"]) for r in read_runs(folder) if r["ok"]}
    by_provider: dict[str, list[str]] = {}
    for name in names:
        by_provider.setdefault(RATINGS[name].provider, []).append(name)

    def one_provider(provider: str) -> None:
        for name in by_provider[provider]:
            failed = 0
            for task, case in ((t, c) for t, held in cases.items() for c in held):
                if (name, task, case["case"]) in done or failed == GIVE_UP_AFTER:
                    continue
                time.sleep(REST.get(provider, 0.0))
                row = ask_when_free(tiers[name], task, case)
                failed = 0 if row["ok"] else failed + 1
                with lock, (folder / RUNS).open("a", encoding="utf-8") as log:
                    log.write(json.dumps(row, ensure_ascii=False) + "\n")
                said = row.get("accuracy", row.get("error", ""))
                line = f"{task} {case['case']} {name}: {said} {row['seconds']:.0f}s"
                print(line[:200], flush=True)
            if failed == GIVE_UP_AFTER:
                print(f"CUT after {failed} failures in a row: {name}", flush=True)

    with ThreadPoolExecutor(len(by_provider)) as pool:
        list(pool.map(one_provider, by_provider))


def report(folder: Path) -> None:
    """The rows of accuracy.py for each task, the best model first. The saved answers
    are scored again, so a corrected pattern of a case needs no new call."""
    rows = read_runs(folder)
    for task, held in read_cases(folder).items():
        cases = {case["case"]: case for case in held}
        for r in rows:
            if r["ok"] and r["task"] == task and r["case"] in cases:
                given = (r.get("text") or "", r.get("arguments") or {})
                r["accuracy"], r["invented"] = score(cases[r["case"]], *given)
        print(f'    "{task}": {{')
        table = []
        for family in dict.fromkeys(RATINGS[r["tier"]].family for r in rows):
            mine = [r for r in rows if RATINGS[r["tier"]].family == family]
            # Several tiers of one model: the first good answer to each case counts.
            first: dict[str, dict[str, Any]] = {}
            for r in mine:
                if r["ok"] and r["task"] == task:
                    first.setdefault(r["case"], r)
            if not first:
                continue
            accuracy = statistics.mean(r["accuracy"] for r in first.values())
            seconds = statistics.median(r["seconds"] for r in first.values())
            invented = sum(r["invented"] for r in first.values())
            table.append((accuracy, -seconds, family, len(first), invented))
        for accuracy, seconds, family, count, invented in sorted(table, reverse=True):
            made_up = f"  # invented {invented}" if invented else ""
            values = f"({accuracy:.2f}, {-seconds:.1f}, {count})"
            print(f'        "{family}": {values},{made_up}')
        print("    },")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("what", choices=["run", "report"])
    parser.add_argument("cases", type=Path)
    parser.add_argument("tiers", nargs="*")
    given = parser.parse_args()
    load_env()
    if given.what == "run":
        run(given.cases, given.tiers)
    report(given.cases)


if __name__ == "__main__":
    main()
