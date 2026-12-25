"""Build the cases that are made from the history of a project.

    python -m scripts.cases.undo_repairs

Two kinds: a part of a big project (R1, R2, R3), and a CHANGED COPY (P1, P2, P3, CE1):
B is A with real repairs of the project undone, so its faults are real ones. The
recipe of the big ones is `test_cases/big_pairs_recipe.json`; a case may also name the
repairs in its answers (`undo`). The projects are cloned with their history into
`test_cases/sources`, which git ignores. A side that exists is left as it is. The
downloaded code is only copied, never run.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from scripts.cases.cases import QUESTIONS, load_cases

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "test_cases"
RECIPE = CASES / "big_pairs_recipe.json"
SOURCES = CASES / "sources"

# The selection rule of every side: no tests, test data, docs or examples.
# A side may bring a folder back with "also".
LEFT_OUT = re.compile(
    r"(^|/)(tests?|testdata|toml-test|_?examples?|docs?|benchmarks?|bench|\.github)"
    r"(/|$)|(^|/)test_[^/]*\.py$"
)


def wanted(path: str, side: dict) -> bool:
    """Whether a file of a repo belongs to this side of a pair."""
    if not path.endswith(side["suffix"]) or path.endswith("_test.go"):
        return False
    if any(path.startswith(extra + "/") for extra in side.get("also", [])):
        return True
    if LEFT_OUT.search(path):
        return False
    for rule in side["keep"]:
        if rule.endswith("/*"):  # the files of one folder, not of its subfolders
            if path.rpartition("/")[0] == rule[:-2]:
                return True
        elif rule == "*":  # the files at the top of the repo
            if "/" not in path:
                return True
        elif rule in ("**", path) or path.startswith(rule + "/"):
            return True
    return False


def git_out(repo: Path, *args: str) -> bytes:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True
    ).stdout


def checkout(folder: Path, url: str, commit: str) -> Path:
    if not folder.exists():
        # The whole history: a planted B is made from old commits.
        subprocess.run(
            ["git", "clone", "-q", "-c", "core.autocrlf=false", url, str(folder)],
            check=True,
        )
        git_out(folder, "checkout", "-q", commit)
    head = git_out(folder, "rev-parse", "HEAD").decode().strip()
    if head != commit:
        raise SystemExit(f"{folder.name} is at {head}, the recipe says {commit}")
    return folder


def copy_side(repo: Path, target: Path, side: dict) -> int:
    count = 0
    for found in sorted(repo.rglob("*")):
        relative = found.relative_to(repo).as_posix()
        if relative.startswith(".git/") or found.is_symlink() or not found.is_file():
            continue
        if wanted(relative, side):
            (target / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(found, target / relative)
            count += 1
    return count


def plant(repo: Path, a: Path, b: Path, commits: list[str]) -> None:
    """B is A with real commits undone, the newest first."""
    shutil.copytree(a, b)
    newest_first = sorted(
        commits,
        key=lambda c: int(git_out(repo, "show", "-s", "--format=%ct", c)),
        reverse=True,
    )
    for commit in newest_first:
        touched = git_out(repo, "diff", "--name-only", f"{commit}~1", commit)
        names = [n for n in touched.decode("utf-8").split() if (a / n).is_file()]
        if not names:
            raise SystemExit(f"{commit} touches no file of A")
        patch = git_out(repo, "diff", f"{commit}~1", commit, "--", *names)
        # core.autocrlf=false: with it on, git writes CRLF into every patched
        # file, so the changed files of B would differ from A in every line.
        done = subprocess.run(
            ["git", "-c", "core.autocrlf=false", "apply", "-R"]
            + ["--whitespace=nowarn", "-"],
            cwd=b,
            input=patch,
            capture_output=True,
            # B stands inside this repository, and there `git apply` would skip
            # every file without a word. So git may not look above B.
            env={**os.environ, "GIT_CEILING_DIRECTORIES": b.parent.as_posix()},
        )
        if done.returncode:
            raise SystemExit(f"cannot undo {commit}: {done.stderr.decode()}")
        print(f"{b.parent.name} B: undid {commit} in {', '.join(names)}")


def recipes() -> list[tuple[Path, dict]]:
    """(the folder of the case, what to build)."""
    big = json.loads(RECIPE.read_text(encoding="utf-8"))["pairs"]
    found = [(QUESTIONS / "development" / pair["id"], pair) for pair in big]
    for case in load_cases():
        if "undo" in case.key:
            side = case.about["A"]
            name = side["source"].rpartition("/")[2]
            whole = {
                "repo": name,
                "url": side["source"],
                "commit": side["commit"],
                "suffix": ".py",
                "keep": [name],
            }
            repairs = {"undo_fixes": case.key["undo"], "undo_harmless": []}
            found.append((case.folder, {"id": case.name, "A": whole, **repairs}))
    return found


def main() -> None:
    SOURCES.mkdir(parents=True, exist_ok=True)
    for folder, pair in recipes():
        for letter in ("A", "B"):
            if letter not in pair or (folder / letter).exists():
                continue
            side = pair[letter]
            repo = checkout(SOURCES / side["repo"], side["url"], side["commit"])
            count = copy_side(repo, folder / letter, side)
            print(f"{pair['id']} {letter}: {count} files from {side['repo']}")
        if "undo_fixes" in pair and not (folder / "B").exists():
            side = pair["A"]
            repo = checkout(SOURCES / side["repo"], side["url"], side["commit"])
            commits = pair["undo_fixes"] + pair["undo_harmless"]
            plant(repo, folder / "A", folder / "B", commits)


if __name__ == "__main__":
    main()
