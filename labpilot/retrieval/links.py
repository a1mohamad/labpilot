"""LINKS from a piece of code: what it uses and who uses it (D175). Code only.

A step reads one function, but the reason often stands somewhere else: the value of
a setting in a config file, the parent class that holds the loop, the caller that
passes another argument. Added code (+S, up to 8,000 tokens a side) was too much,
so code writes a short list instead: the VALUE of a setting, and only the name and
the place of the rest. The model opens what it needs.

Python is followed with `ast`. For other languages the names are looked up in the
files of the side. A name that is not in the side (a library) is left out, and a
name that looks like ours but cannot be found is written as "not found".
"""

from __future__ import annotations

import ast
import re
import textwrap
from collections.abc import Mapping
from dataclasses import dataclass

from labpilot.retrieval.imports import resolve
from labpilot.retrieval.settings import settings_of
from labpilot.retrieval.units import Unit, lines_of, units_of

SETTING = "setting"
USES = "uses"
PARENT = "parent class"
CALLED_BY = "used by"
NOT_FOUND = "not found"

LINKS_SHOWN = 14
VALUE_CHARS = 60
_WORD = re.compile(r"[A-Za-z_]\w{2,}")


@dataclass(frozen=True, slots=True)
class Link:
    kind: str
    name: str
    source: str = ""
    line: int = 0
    value: str = ""


def _values(files: Mapping[str, str]) -> dict[str, list[Link]]:
    """Every setting of a side by its name: `batch-size` and `batch_size` are one."""
    found: dict[str, list[Link]] = {}
    for source, text in files.items():
        for _, name, value, line in settings_of(source, text):
            link = Link(SETTING, name, source, line, value[:VALUE_CHARS])
            found.setdefault(_flat(name), []).append(link)
    return found


def _flat(name: str) -> str:
    return name.lower().replace("-", "_")


class SideLinks:
    """The definitions and the settings of one side, read once for a question."""

    def __init__(self, files: Mapping[str, str]) -> None:
        self.files = files
        self.units = {source: units_of(source, text) for source, text in files.items()}
        self.defined: dict[str, list[tuple[str, Unit]]] = {}
        for source, units in self.units.items():
            for unit in units:
                short = unit.name.rsplit(".", 1)[-1]
                if not unit.name.startswith("cell "):
                    self.defined.setdefault(short, []).append((source, unit))
        self.values = _values(files)
        self._import_lines: dict[str, list[ast.ImportFrom]] = {}

    def of(self, source: str, start: int, end: int) -> tuple[Link, ...]:
        """The links of some lines: the settings first, then the parent classes, what
        it uses, and who uses it."""
        code = lines_of(self.files[source], start, end)
        names, parents = _names(source, code)
        here = {
            u.name.rsplit(".", 1)[-1]
            for u in self.units[source]
            if start <= u.start and u.end <= end
        }
        out: list[Link] = []
        for name in names:
            out += self._setting(name, source, start, end)
        for name in parents:
            out += self._definition(PARENT, name, source)
        for name in names:
            if name not in parents and name not in here:
                out += self._definition(USES, name, source)
        out += self._callers(here, source, start, end)
        return tuple(dict.fromkeys(out))[:LINKS_SHOWN]

    def _setting(self, name: str, source: str, start: int, end: int) -> list[Link]:
        hits = [v for v in self.values.get(_flat(name), []) if v.value != "None"]
        if any(v.source == source and start <= v.line <= end for v in hits):
            return []  # the piece shows it itself
        # The same file first; a name with many values elsewhere says nothing.
        mine = [v for v in hits if v.source == source]
        return mine[:1] or (hits[:2] if len(hits) <= 3 else [])

    def _definition(self, kind: str, name: str, source: str) -> list[Link]:
        """Where `name` is defined. A name from a library gives nothing; one that is
        imported from this work and cannot be found says so."""
        target, ours = self._imported(source, name)
        places = self.defined.get(name, [])
        if not places:
            return [Link(NOT_FOUND, name)] if ours else []
        best = next((p for p in places if p[0] == target), None)
        best = best or next((p for p in places if p[0] == source), places[0])
        return [Link(kind, best[1].name, best[0], best[1].start)]

    def _imported(self, source: str, name: str) -> tuple[str | None, bool]:
        """(the file `source` imports `name` from, is that module a part of this
        work?). Python only."""
        for node in self._imports(source):
            if any((alias.asname or alias.name) == name for alias in node.names):
                target = resolve(source, node.module, node.level, self.files.keys())
                top = (node.module or "").split(".")[0]
                ours = node.level > 0 or any(
                    top in path.split("/")[:-1] for path in self.files
                )
                return target, ours
        return None, False

    def _imports(self, source: str) -> list[ast.ImportFrom]:
        if source not in self._import_lines:
            tree = None
            if source.lower().endswith(".py"):
                try:
                    tree = ast.parse(self.files[source])
                except SyntaxError:
                    tree = None
            nodes = ast.walk(tree) if tree is not None else ()
            self._import_lines[source] = [
                node for node in nodes if isinstance(node, ast.ImportFrom)
            ]
        return self._import_lines[source]

    def _callers(self, names: set[str], source: str, start: int, end: int):
        """The units that name one of `names`: a special method has no caller."""
        wanted = {n for n in names if len(n) > 2 and not n.startswith("__")}
        if not wanted:
            return []
        pattern = re.compile(rf"\b({'|'.join(map(re.escape, sorted(wanted)))})\s*\(")
        out = []
        for other, text in self.files.items():
            for number, line in enumerate(text.split("\n"), 1):
                inside = other == source and start <= number <= end
                if inside or not pattern.search(line):
                    continue
                if re.match(r"\s*(?:async\s+)?(?:def|func|fn|class)\b", line):
                    continue
                holders = [u for u in self.units[other] if u.holds(number)]
                name = min(holders, key=lambda u: u.lines).name if holders else ""
                out.append(Link(CALLED_BY, name or "the top level", other, number))
        firsts = {(link.source, link.name): link for link in reversed(out)}
        return list(reversed(firsts.values()))[:4]


def _names(source: str, code: str) -> tuple[list[str], list[str]]:
    """(every name the code uses, its parent classes), first used first."""
    try:
        tree = ast.parse(textwrap.dedent(code)) if source.endswith(".py") else None
    except SyntaxError:
        tree = None
    if tree is None:
        return list(dict.fromkeys(_WORD.findall(code))), []
    names: list[tuple[int, int, str]] = []
    parents: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            names.append((node.lineno, node.col_offset, node.id))
        elif isinstance(node, ast.Attribute):
            names.append((node.lineno, node.end_col_offset or 0, node.attr))
        elif isinstance(node, ast.arg):
            names.append((node.lineno, node.col_offset, node.arg))
        elif isinstance(node, ast.ClassDef):
            for base in node.bases:
                name = ast.unparse(base).split("[")[0].rsplit(".", 1)[-1]
                parents.append(name)
    return list(dict.fromkeys(n for _, _, n in sorted(names))), parents


def link_line(link: Link) -> str:
    if link.kind == NOT_FOUND:
        return f"{link.name}: {NOT_FOUND} in this work"
    if link.kind == SETTING:
        return f"{link.name} = {link.value} ({link.source})"
    return f"{link.kind}: {link.name} ({link.source})"
