"""The COPY CHECK: which files of B are copies of files of A (D176, M39). Code only.

When B started as a copy of A, the changed lines ARE the evidence: no search and
no guess is needed. The check runs for each FILE, so one copied file in a new
project is seen too. Only a code side is compared this way.
"""

from __future__ import annotations

import difflib
from collections.abc import Mapping
from dataclasses import dataclass

IDENTICAL = "identical"
CHANGED = "changed"
NEW = "new"

# From this share of equal lines a file counts as a changed copy. A first guess:
# two different scripts of one library share imports and small lines (under 0.4 on
# the study pairs), a copy with planted changes shares more than 0.9.
COPY_SHARE = 0.6
# A file with fewer lines than this is too small to say "a copy" from a share.
MIN_LINES = 8


@dataclass(frozen=True, slots=True)
class Change:
    """One changed place: lines of A and lines of B (0, 0 = nothing on that side)."""

    a_start: int
    a_end: int
    b_start: int
    b_end: int


@dataclass(frozen=True, slots=True)
class FileCopy:
    """What one file of B is. `a_source` is "" for a new file."""

    b_source: str
    a_source: str
    kind: str
    changes: tuple[Change, ...] = ()


def _lines(text: str) -> list[str]:
    return [line.rstrip() for line in text.split("\n")]


def _whole(text: str) -> str:
    return "\n".join(_lines(text)).strip()


def _full(lines: list[str]) -> set[str]:
    return {line.strip() for line in lines if len(line.strip()) > 3}


def _share(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(b) if b else 0.0


def _changes(a: list[str], b: list[str]) -> tuple[Change, ...]:
    matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)
    found = []
    for tag, a1, a2, b1, b2 in matcher.get_opcodes():
        if tag == "equal" or not any(x.strip() for x in (*a[a1:a2], *b[b1:b2])):
            continue
        a_lines = (a1 + 1, a2) if a2 > a1 else (0, 0)
        b_lines = (b1 + 1, b2) if b2 > b1 else (0, 0)
        found.append(Change(*a_lines, *b_lines))
    return tuple(found)


def check_copies(a: Mapping[str, str], b: Mapping[str, str]) -> tuple[FileCopy, ...]:
    """Each file of B: identical to a file of A, a changed copy, or new.

    The file of A with the same path or name is tried first, then the one that
    shares the most lines.
    """
    a_lines = {source: _lines(text) for source, text in a.items()}
    a_full = {source: _full(lines) for source, lines in a_lines.items()}
    by_text = {_whole(text): source for source, text in a.items()}
    out = []
    for source, text in b.items():
        lines = _lines(text)
        same = by_text.get(_whole(text))
        if same is not None:
            out.append(FileCopy(source, same, IDENTICAL))
            continue
        mine = _full(lines)
        name = source.rsplit("/", 1)[-1]
        best = max(
            a_full,
            key=lambda other: (
                _share(a_full[other], mine),
                other.rsplit("/", 1)[-1] == name,
            ),
            default=None,
        )
        if (
            best is None
            or len(mine) < MIN_LINES
            or _share(a_full[best], mine) < COPY_SHARE
        ):
            out.append(FileCopy(source, "", NEW))
            continue
        out.append(FileCopy(source, best, CHANGED, _changes(a_lines[best], lines)))
    return tuple(out)


def only_in_a(
    a: Mapping[str, str], b: Mapping[str, str], copies: tuple[FileCopy, ...]
) -> tuple[str, ...]:
    """The files of A that B left out: no file of B is a copy of them, and their text
    stands in no file of B under another name. An empty file is nothing to miss."""
    used = {copy.a_source for copy in copies}
    held = {_whole(text) for text in b.values()}
    held |= {_whole(a[source]) for source in used if source}
    return tuple(
        source
        for source, text in a.items()
        if source not in used and _whole(text) and _whole(text) not in held
    )
