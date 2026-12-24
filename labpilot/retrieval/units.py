"""The UNITS of a file: its functions, classes and sections, with their lines (D174).

A chunk FINDS a place, but it is often half of a function. A comparison of half a
function says "B does not do X" when X stands in the other half (M86). So every
place that a search finds is widened to its whole unit before a model reads it.

Python is read with `ast` (a notebook cell by cell), other languages by the line
that starts a function or a type, and a text by its headings. Lines count from 1.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Sequence
from dataclasses import dataclass

from labpilot.ingest import CELL_MARK, without_outputs
from labpilot.tokens import estimate_tokens

# A unit bigger than this is not sent whole: its smaller parts are used.
UNIT_TOKENS = 2_500
# Lines around a place that lies in no unit (a script's top level).
AROUND_LINES = 20

_DEFINITION = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
_CODE_START = re.compile(
    r"^(?:export\s+|pub(?:\([^)]*\))?\s+|public\s+|private\s+|protected\s+|static\s+"
    r"|async\s+|default\s+|abstract\s+|final\s+)*"
    r"(?:func\s+(?:\([^)]*\)\s*)?|fn\s+|function\s*\*?\s*|class\s+|struct\s+|enum\s+"
    r"|trait\s+|impl(?:<[^>]*>)?\s+|interface\s+|type\s+|def\s+)(\w+)"
)
_GO_RECEIVER = re.compile(r"^func\s+\(\s*\w*\s*\*?(\w+)")
_HEADING = re.compile(
    r"^(?:#{1,4}\s+(.{2,90})|\s{0,3}(\d{1,2}(?:\.\d{1,2}){0,3}\.?\s{1,3}[A-Z].{2,80}))$"
)


@dataclass(frozen=True, slots=True)
class Unit:
    """One function, class, cell or section. `name` is "Trainer.fit" for a method."""

    name: str
    start: int
    end: int

    def holds(self, line: int) -> bool:
        return self.start <= line <= self.end

    @property
    def lines(self) -> int:
        return self.end - self.start + 1


def units_of(source: str, text: str) -> tuple[Unit, ...]:
    """Every unit of a file, a class before its methods."""
    lower = source.lower()
    if lower.endswith(".py"):
        return _python_units(text)
    if lower.endswith(".ipynb"):
        return _notebook_units(text)
    lines = text.split("\n")
    if lower.endswith((".md", ".txt", ".rst", ".pdf", ".docx", ".html")):
        return _heading_units(lines)
    return _pattern_units(lines)


def _python_units(code: str, shift: int = 0) -> tuple[Unit, ...]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return _pattern_units(code.split("\n"), shift)
    found: list[Unit] = []

    def visit(body: Sequence[ast.stmt], owner: str) -> None:
        for node in body:
            if not isinstance(node, _DEFINITION):
                continue
            first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
            name = f"{owner}.{node.name}" if owner else node.name
            last = node.end_lineno or node.lineno
            found.append(Unit(name, first + shift, last + shift))
            if isinstance(node, ast.ClassDef):
                visit(node.body, name)

    visit(tree.body, "")
    return tuple(found)


def _notebook_units(text: str) -> tuple[Unit, ...]:
    """Each cell is a unit, and so is each function inside a code cell."""
    lines = without_outputs(text).split("\n")
    marks = [(n, m) for n, line in enumerate(lines, 1) if (m := CELL_MARK.match(line))]
    found: list[Unit] = []
    for i, (first, mark) in enumerate(marks):
        last = marks[i + 1][0] - 1 if i + 1 < len(marks) else len(lines)
        found.append(Unit(f"cell {mark.group(1)}", first, last))
        if mark.group(2) == "code":
            body = [
                "" if ln.lstrip().startswith(("!", "%")) else ln
                for ln in lines[first:last]
            ]
            found += _python_units("\n".join(body), first)
    return tuple(found)


def _pattern_units(lines: Sequence[str], shift: int = 0) -> tuple[Unit, ...]:
    """A unit runs from its first line to the line before the next one that starts
    at the same or a smaller indent."""
    starts: list[tuple[int, int, str]] = []
    for number, line in enumerate(lines, 1):
        found = _CODE_START.match(line.strip())
        if found:
            receiver = _GO_RECEIVER.match(line)
            name = f"{receiver[1]}.{found[1]}" if receiver else found[1]
            starts.append((number, len(line) - len(line.lstrip()), name))
    units: list[Unit] = []
    for i, (number, indent, name) in enumerate(starts):
        after = (n for n, other, _ in starts[i + 1 :] if other <= indent)
        last = next(after, len(lines) + 1) - 1
        while last > number and not lines[last - 1].strip():
            last -= 1
        units.append(Unit(name, number + shift, last + shift))
    return tuple(units)


def _heading_units(lines: Sequence[str]) -> tuple[Unit, ...]:
    starts = [
        (n, (m[1] or m[2]).strip())
        for n, line in enumerate(lines, 1)
        if (m := _HEADING.match(line)) and "...." not in line
    ]
    ends = [n - 1 for n, _ in starts[1:]] + [len(lines)]
    return tuple(
        Unit(name, start, end)
        for (start, name), end in zip(starts, ends, strict=True)
        if end >= start
    )


def lines_of(text: str, start: int, end: int) -> str:
    return "\n".join(text.split("\n")[start - 1 : end])


def unit_at(
    source: str, text: str, start: int, end: int, *, limit: int = UNIT_TOKENS
) -> Unit:
    """The whole unit around some lines: the BIGGEST one that fits `limit`.

    So a hit in a small method brings its class, and a hit in a huge class brings
    only the method. Lines in no unit, or in units that are all too big, bring
    the lines themselves with a few around them.
    """
    total = text.count("\n") + 1
    around = [u for u in units_of(source, text) if u.holds(start) and u.holds(end)]
    for unit in sorted(around, key=lambda u: -u.lines):
        if estimate_tokens(lines_of(text, unit.start, unit.end)) <= limit:
            return unit
    named = min(around, key=lambda u: u.lines).name if around else ""
    return Unit(
        named, max(1, start - AROUND_LINES), min(total, max(start, end) + AROUND_LINES)
    )


def find_unit(source: str, text: str, name: str) -> Unit | None:
    """The unit with this name: the full name first, then its last part.

    "Trainer.fit" is found as itself; "fit" finds it when no unit is called just
    "fit"; a section is found by a part of its title.
    """
    wanted = name.strip().strip("()").lower()
    if not wanted:
        return None
    units = units_of(source, text)
    for same in (
        lambda u: u.name.lower() == wanted,
        lambda u: u.name.lower().rsplit(".", 1)[-1] == wanted.rsplit(".", 1)[-1],
        lambda u: len(wanted) > 3 and wanted in u.name.lower(),
    ):
        hits = [u for u in units if same(u)]
        if hits:
            return hits[0]
    return None
