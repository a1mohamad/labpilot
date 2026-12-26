"""The MATCH TABLE and the ONE-SIDE LISTS of a pair (slice 12: D153, D155). Code only.

Both sides are code. Every setting of both sides is read completely (all default
arguments, class and module assignments, dataclass fields, argparse defaults, Go
and Rust constants). Files that do the same job are paired by the words of their
paths and the names they share. Then:
  the match table      settings with the SAME name and a DIFFERENT value;
  the one-side lists   public names (functions, classes, methods, settings) that a
                       file has and that appear NOWHERE on the other side, and the
                       files that pair with nothing.
Names are compared after lower-casing and removing "_" and "-"; a name that
starts another name of 5 letters or more also matches (train_freq and
train_frequency). A renamed setting is not found, and both texts say so.

The agent reads the table in every turn, a comparison gets both as candidates to check,
and the answer copies its values from the table (D155, D174).
"""

from __future__ import annotations

import ast
import re
from bisect import bisect_left
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from labpilot.ingest import is_code
from labpilot.retrieval import (
    CALLED,
    DEFAULT,
    RUNNING,
    all_settings_of,
    is_config,
    names_of,
)
from labpilot.tokens import estimate_tokens

# 2: config files (YAML, TOML, INI, JSON) are read too. 3: values that Python code sets
# while it runs, options with two names, and no match of `model` with `model_ema`. It is
# in the key of a saved comparison, because the comparison reads this table.
MATCH_VERSION = 3

MAX_FILE_PAIRS = 12
MAX_DIFFS = 14
MAX_TABLE_TOKENS = 3_000
LINE_CHARS = 110  # what is shown of the line of a setting
MAX_ONLY_PAIRS = 8
MAX_ONLY_NAMES = 10
MAX_LONE_FILES = 10
MAX_ONLY_TOKENS = 1_400
GENERIC = {"py", "go", "rs", "ipynb", "init", "main", "src", "lib", "utils", "util"}
GENERIC |= {"common", "test", "tests"}


def _has_settings(source: str) -> bool:
    return is_code(source) or is_config(source)


def _norm(name: str) -> str:
    return re.sub(r"[_\-]", "", name.lower())


def _same(a: str, b: str) -> bool:
    return a == b or (min(len(a), len(b)) >= 5 and (a.startswith(b) or b.startswith(a)))


def _subtokens(name: str) -> set[str]:
    parts = re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", name)
    return {p.lower() for p in parts if len(p) > 1}


def _words(source: str) -> set[str]:
    return {w for w in re.split(r"[/_.\-]", source.lower()) if w and w not in GENERIC}


def _ordered_words(name: str) -> list[str]:
    return [w.lower() for w in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", name)]


def _same_setting(a: str, b: str) -> bool:
    """The same name, or the same words of which some are cut: train_freq and
    train_frequency. `model` and `model_ema_decay` are two settings."""
    if _norm(a) == _norm(b):
        return True
    first, second = _ordered_words(a), _ordered_words(b)
    if len(first) != len(second) or len(_norm(a)) < 5 or len(_norm(b)) < 5:
        return False
    return all(x.startswith(y) or y.startswith(x) for x, y in zip(first, second))  # noqa: B905


def _twin(
    name: str, others: list[tuple[str, str, str, int]]
) -> tuple[str, str, str, int] | None:
    """The setting of the other file with this name, the exact name first."""
    exact = [one for one in others if _norm(one[1]) == _norm(name)]
    return next(iter(exact or [o for o in others if _same_setting(name, o[1])]), None)


def _number(value: str) -> object:
    try:
        found = ast.literal_eval(value)
    except (ValueError, SyntaxError):
        return value.strip("'\"")
    if isinstance(found, (int, float)) and not isinstance(found, bool):
        return float(found)
    return found


class NameIndex:
    """The names of one side or file, ready for quick questions.

    `same(norm)`: is `_same(norm, m)` true for ANY name m here? `similar(name)`:
    is any name here the same by `_same`, or sharing at least 60% of its word
    parts (train_freq and freq_train)? Both answer without trying every name: a
    set for the exact name, a sorted list for "a name that starts with it", its
    own prefixes for "it starts with a name", and an index of word parts.
    Measured 2026-12-07: the plain loops took 172 s on 2,000 files a side; the
    output on all 21 study pairs is the same as theirs.
    """

    def __init__(self, names: Iterable[str]) -> None:
        unique = list(dict.fromkeys(names))
        self.norms = {_norm(n) for n in unique}
        self.ordered = sorted(self.norms)
        self.parts = [_subtokens(n) for n in unique]
        self.by_part: dict[str, list[int]] = {}
        for number, parts in enumerate(self.parts):
            for part in parts:
                self.by_part.setdefault(part, []).append(number)
        self._similar: dict[str, bool] = {}

    def same(self, norm: str) -> bool:
        if norm in self.norms:
            return True
        if len(norm) < 5:
            return False
        at = bisect_left(self.ordered, norm)
        if at < len(self.ordered) and self.ordered[at].startswith(norm):
            return True
        return any(norm[:k] in self.norms for k in range(5, len(norm)))

    def similar(self, name: str) -> bool:
        if name not in self._similar:
            self._similar[name] = self._find_similar(name)
        return self._similar[name]

    def _find_similar(self, name: str) -> bool:
        if self.same(_norm(name)):
            return True
        mine = _subtokens(name)
        seen: set[int] = set()
        for part in mine:
            for number in self.by_part.get(part, ()):
                if number in seen:
                    continue
                seen.add(number)
                theirs = self.parts[number]
                if len(mine & theirs) / len(mine | theirs) >= 0.6:
                    return True
        return False


def _pairs(
    a: Mapping[str, list[str]], b: Mapping[str, list[str]], *, fuzzy: bool
) -> list[tuple[float, str, str]]:
    """Each file of B with the file of A that does the same job, best first.

    The score: the words the two paths share, and 0.03 for each name of the B
    file that the A file also has (by `_similar` when `fuzzy`, else `_same`).
    """
    words_a = {fa: _words(fa) for fa in a}
    index_a = {fa: NameIndex(names) for fa, names in a.items()}
    out: list[tuple[float, str, str]] = []
    for fb, names_b in b.items():
        wb = _words(fb)
        norms_b = [_norm(x) for x in names_b]
        best: tuple[float, str] | None = None
        for fa, index in index_a.items():
            wa = words_a[fa]
            overlap = len(wa & wb) / max(1, len(wa | wb))
            if fuzzy:
                shared = sum(1 for x in names_b if index.similar(x))
            else:
                shared = sum(1 for x in norms_b if index.same(x))
            score = overlap + 0.03 * shared
            if (overlap > 0 or shared >= 3) and (best is None or score > best[0]):
                best = (score, fa)
        if best:
            out.append((best[0], best[1], fb))
    return sorted(out, key=lambda t: -t[0])


@dataclass(frozen=True, slots=True)
class SettingPair:
    """One setting that both sides have, each with its value and its line."""

    file_a: str
    file_b: str
    name_a: str
    value_a: str
    line_a: int
    name_b: str
    value_b: str
    line_b: int
    owner_a: str = ""
    owner_b: str = ""

    @property
    def equal(self) -> bool:
        return _number(self.value_a) == _number(self.value_b)

    @property
    def declared(self) -> bool:
        """Both values are settings, and not only a value inside running code: the
        `bias=False` of one call says nothing about the whole network."""
        owners = (self.owner_a, self.owner_b)
        return not any(owner.startswith((CALLED, RUNNING)) for owner in owners)

    @property
    def one_level(self) -> bool:
        """An option against an option, or a default argument against another one. A
        default argument may be overwritten by the option of a script."""
        return self.owner_a.startswith(DEFAULT) == self.owner_b.startswith(DEFAULT)


def setting_pairs(
    files_a: Mapping[str, str], files_b: Mapping[str, str]
) -> list[SettingPair]:
    """Every setting with the same name in two files that do the same job, the best
    pair of files first; also those with the same value."""
    a = {f: all_settings_of(f, t) for f, t in files_a.items() if _has_settings(f)}
    b = {f: all_settings_of(f, t) for f, t in files_b.items() if _has_settings(f)}
    a, b = {f: s for f, s in a.items() if s}, {f: s for f, s in b.items() if s}
    a_names = {f: [_norm(n) for _, n, _, _ in s] for f, s in a.items()}
    b_names = {f: [_norm(n) for _, n, _, _ in s] for f, s in b.items()}
    found: list[SettingPair] = []
    for _, fa, fb in _pairs(a_names, b_names, fuzzy=False):
        told: set[tuple[int, int, str, str]] = set()
        for owner_a, name_a, value_a, line_a in a[fa]:
            twin = _twin(name_a, b[fb])
            if twin is None:
                continue
            owner_b, name_b, value_b, line_b = twin
            # One option with two names is one setting: the same lines, the same values.
            if (line_a, line_b, value_a, value_b) in told:
                continue
            told.add((line_a, line_b, value_a, value_b))
            found.append(
                SettingPair(
                    fa,
                    fb,
                    name_a,
                    value_a,
                    line_a,
                    name_b,
                    value_b,
                    line_b,
                    owner_a,
                    owner_b,
                )
            )
    return found


def match_table(
    files_a: Mapping[str, str], files_b: Mapping[str, str], *, quoted: bool = False
) -> str:
    """Settings with the same name and a different value, by pair of files. `quoted`
    shows the real line of each instead of its number, so a model can quote it."""

    def shown(side: str, name: str, value: str, text: str, line: int) -> str:
        if not quoted:
            return f"{name} = {value} ({side} L{line})"
        code = text.split("\n")[line - 1].strip()[:LINE_CHARS]
        return f"{name} = {value} ({side}: `{code}`)"

    by_files: dict[tuple[str, str], list[SettingPair]] = {}
    for one in setting_pairs(files_a, files_b):
        by_files.setdefault((one.file_a, one.file_b), []).append(one)
    groups: dict[tuple[str, tuple[str, ...]], list[str]] = {}
    same_values: dict[tuple[str, tuple[str, ...]], int] = {}
    for (fa, fb), pairs in by_files.items():
        diffs = [
            f"{shown('A', p.name_a, p.value_a, files_a[fa], p.line_a)} | "
            f"{shown('B', p.name_b, p.value_b, files_b[fb], p.line_b)}"
            for p in pairs
            if not p.equal
        ]
        key = (fa, tuple(dict.fromkeys(diffs)))
        if key[1]:
            groups.setdefault(key, []).append(fb)
            same_values[key] = sum(p.equal for p in pairs)
    lines: list[str] = []
    for (fa, diffs), fbs in list(groups.items())[:MAX_FILE_PAIRS]:
        more = " ..." if len(fbs) > 4 else ""
        lines.append(
            f"A {fa}  <->  B {', '.join(fbs[:4])}{more}  ({len(diffs)} same name with "
            f"a different value, {same_values[(fa, diffs)]} same value)"
        )
        lines += [f"  - {d}" for d in diffs[:MAX_DIFFS]]
        if estimate_tokens("\n".join(lines)) > MAX_TABLE_TOKENS:
            break
    if not lines:
        return ""
    return (
        "Pairs of files that seem to do the same job, and their settings with the SAME "
        "NAME but a DIFFERENT VALUE. Found by code, by name only: a renamed setting is "
        "not found, and a pair may be wrong.\n" + "\n".join(lines)
    )


def one_side_lists(files_a: Mapping[str, str], files_b: Mapping[str, str]) -> str:
    """Public names found in a file of one side and nowhere on the other side."""
    a = {f: names_of(f, t) for f, t in files_a.items() if is_code(f)}
    b = {f: names_of(f, t) for f, t in files_b.items() if is_code(f)}
    a, b = {f: n for f, n in a.items() if n}, {f: n for f, n in b.items() if n}
    all_a = NameIndex(n for names in a.values() for n in names)
    all_b = NameIndex(n for names in b.values() for n in names)
    paired = _pairs(a, b, fuzzy=True)
    rows = []
    for _, fa, fb in paired:
        only_a = [n for n in a[fa] if not all_b.similar(n)]
        only_b = [n for n in b[fb] if not all_a.similar(n)]
        if only_a or only_b:
            rows.append((len(only_a) + len(only_b), fa, fb, only_a, only_b))
    rows.sort(key=lambda r: -r[0])
    lines: list[str] = []
    for _, fa, fb, only_a, only_b in rows[:MAX_ONLY_PAIRS]:
        lines.append(f"A {fa} <-> B {fb}")
        for side, names in (("A", only_a), ("B", only_b)):
            if names:
                more = " ..." if len(names) > MAX_ONLY_NAMES else ""
                listed = ", ".join(names[:MAX_ONLY_NAMES])
                lines.append(f"  only in {side}: {listed}{more}")
        if estimate_tokens("\n".join(lines)) > MAX_ONLY_TOKENS:
            break
    used_a = {fa for _, fa, _ in paired}
    used_b = {fb for _, _, fb in paired}
    for side, files, used in (("A", a, used_a), ("B", b, used_b)):
        lone = [f for f in files if f not in used]
        if lone:
            more = " ..." if len(lone) > MAX_LONE_FILES else ""
            other = "B" if side == "A" else "A"
            listed = ", ".join(lone[:MAX_LONE_FILES])
            head = f"Files of {side} that pair with no file of {other}"
            lines.append(f"{head}: {listed}{more}")
    if not lines:
        return ""
    return (
        "ONLY ON ONE SIDE (made by code): public names, options and settings that a "
        "file has and that appear NOWHERE on the other side. A missing option, "
        "keyword, check or setting can explain a difference; a rename can also look "
        "like this, so check before you trust it.\n" + "\n".join(lines)
    )
