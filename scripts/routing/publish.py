"""Put the result of weekly.py on its own branch and in ONE pull request.

    python -m scripts.routing.publish --dry-run     say what it would do
    python -m scripts.routing.publish               the last step of the workflow

It needs git, `gh` and GH_TOKEN, and no model key. The rules:

- It pushes to BRANCH and to no other branch. It never merges.
- No change: no pull request. The sittings are still pushed to BRANCH, because the
  trust rule needs the last three weeks.
- One pull request at a time: an open one is updated.
- When a person has committed in the open pull request, it is not touched: their
  correction wins.
- A warning without a pull request ends the job with an error, so GitHub sends its
  mail. That is the only red run that needs you.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from scripts.routing._common import REPO
from scripts.routing.weekly import OUT

BRANCH = "auto/model-update"
PROTECTED = ("main", "master")
BOT = "github-actions[bot]"
BOT_MAIL = "41898282+github-actions[bot]@users.noreply.github.com"
FILES = (
    "labpilot/llm/registry/state.py",
    "labpilot/llm/ratings.py",
    "scripts/routing/model_history.json",
)
TITLE = "Models: the weekly update"
TESTS = OUT / "tests.txt"  # the output of the unit tests, written by the workflow

Runner = Callable[..., str]


def run(*command: str) -> str:
    """One git or gh command. It raises when the command fails."""
    done = subprocess.run(
        command,
        cwd=REPO,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    return done.stdout.strip()


def tests_text(outcome: str, path: Path = TESTS) -> str:
    """The unit tests ran in this job: GitHub starts no CI for its own pull request."""
    last = ""
    if path.exists():
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        last = next((s for s in reversed(lines) if s.strip()), "").strip("= ")
    good = outcome == "success"
    verdict = "PASSED" if good else "**FAILED: do not merge before this is repaired**"
    return f"\n### Unit tests of this change: {verdict}\n\n`{last or 'no output'}`\n"


def person_was_here(run: Runner) -> bool:
    """Did somebody else than this job commit on the branch?"""
    if not run("git", "ls-remote", "--heads", "origin", BRANCH):
        return False
    run("git", "fetch", "--depth=20", "origin", f"+refs/heads/{BRANCH}:refs/auto/last")
    return run("git", "log", "-1", "--format=%ae", "refs/auto/last") != BOT_MAIL


def push(run: Runner, branch: str = BRANCH) -> None:
    if branch in PROTECTED or not branch.startswith("auto/"):
        raise SystemExit(f"this job never writes to {branch!r}")
    run("git", "config", "user.name", BOT)
    run("git", "config", "user.email", BOT_MAIL)
    run("git", "checkout", "-B", branch)
    run("git", "add", "--", *FILES)
    if not run("git", "status", "--porcelain", "--", *FILES):
        return
    run("git", "commit", "-m", TITLE, "--", *FILES)
    # The branch belongs to this job and is made again from main every week.
    run("git", "push", "--force", "origin", f"HEAD:refs/heads/{branch}")


def open_pull_request(run: Runner) -> str:
    found = run(
        "gh", "pr", "list", "--head", BRANCH, "--state", "open", "--json", "number"
    )
    numbers = json.loads(found or "[]")
    return str(numbers[0]["number"]) if numbers else ""


def publish(result: dict, body: Path, run: Runner = run) -> str:
    """What was done, in one line."""
    number = open_pull_request(run)
    # Only while it is open: a merged or closed one needs no protection any more.
    if number and person_was_here(run):
        return f"a person has committed in pull request {number}: it was not touched"
    push(run)
    if number:  # also when nothing is left to change: its table must be true
        run("gh", "pr", "edit", number, "--title", TITLE, "--body-file", str(body))
        return f"updated pull request {number}"
    if not result["change"]:
        return "no change: no pull request"
    made = run(
        *("gh", "pr", "create", "--base", "main", "--head", BRANCH),
        *("--title", TITLE, "--body-file", str(body)),
    )
    return f"opened {made}"


def exit_code(result: dict, done: str) -> int:
    """1 when a warning has no pull request that shows it."""
    shown = done.startswith(("opened", "updated"))
    return 1 if result["warnings"] and not shown else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tests", default="failure", help="success or failure")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    result = json.loads((OUT / "result.json").read_text(encoding="utf-8"))
    text = (OUT / "pull_request.md").read_text(encoding="utf-8")
    body = OUT / "body.md"
    body.write_text(text + tests_text(args.tests), encoding="utf-8", newline="\n")
    if args.dry_run:
        verb = "open or update" if result["change"] else "open NO"
        print(f"DRY RUN: it would push {BRANCH} and {verb} pull request")
        done = "opened" if result["change"] else "no change: no pull request"
    else:
        done = publish(result, body)
        print(done)
    for warning in result["warnings"]:
        print(f"::warning::{warning}")
    return exit_code(result, done)


if __name__ == "__main__":
    sys.exit(main())
