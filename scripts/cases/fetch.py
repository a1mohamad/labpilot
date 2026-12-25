"""Download the code and papers of the test cases that are not on this computer.

    python -m scripts.cases.fetch            # every case with a missing A or B
    python -m scripts.cases.fetch RG1 BM1    # only these

A side of a `case.json` says where it comes from: `source` (a GitHub project),
`commit` and `files`, or `url` and `as` for one document. The files are read at that
commit, so the lines of the answer keys stay right. They are only copied, never run,
and git ignores them. A side that exists is left as it is.
"""

from __future__ import annotations

import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

from scripts.cases.cases import SIDES, Case, load_cases

RAW = "https://raw.githubusercontent.com"
AT_ONCE = 8
TRIES = 3


def read_url(url: str) -> bytes:
    asked = urllib.request.Request(url, headers={"User-Agent": "test-case-fetcher"})
    for attempt in range(TRIES):
        try:
            with urllib.request.urlopen(asked, timeout=40) as answer:
                return answer.read()
        except urllib.error.HTTPError:
            raise
        except OSError:
            if attempt == TRIES - 1:
                raise
            time.sleep(2 * (attempt + 1))
    raise AssertionError("unreachable")


def downloads(side: dict) -> list[tuple[str, str]]:
    """(the address, the path inside the side) of every file."""
    if "url" in side:
        return [(side["url"], side["as"])]
    project = side["source"].removeprefix("https://github.com/")
    strip = side.get("strip", "")
    return [
        (f"{RAW}/{project}/{side['commit']}/{quote(path)}", path.removeprefix(strip))
        for path in side.get("files", ())
    ]


def fetch(case: Case, pool: ThreadPoolExecutor) -> str:
    """Both sides of one case. A side is written only when all its files are here, so
    a broken connection never leaves half a side behind."""
    done = []
    for letter in SIDES:
        side = case.about.get(letter)
        folder = case.folder / letter
        if not side or folder.is_dir():
            continue
        wanted = downloads(side)
        if not wanted:
            done.append(f"{letter}: no address, see the README")
            continue
        texts = list(pool.map(read_url, [url for url, _ in wanted]))
        for (_, name), text in zip(wanted, texts, strict=True):
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(text)
        done.append(f"{letter}: {len(wanted)} file(s)")
    return f"{case.name}: " + (", ".join(done) or "already here")


def main(names: list[str]) -> None:
    cases = [c for c in load_cases() if not names or c.id in names]
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for case in cases:
            try:
                print(fetch(case, pool), flush=True)
            except OSError as problem:
                print(f"{case.name}: NOT complete, run it again ({problem})")


if __name__ == "__main__":
    main(sys.argv[1:])
