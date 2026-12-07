"""+S: the definitions a named file uses from other files of its side (D155).

The planner names the files that hold the part a question is about. But a part
is often spread over several files: `class Trainer(BaseTrainer)` in train.py
reads nothing about the loop that BaseTrainer holds in base.py. Reading every
imported file WHOLE (+X) doubled the reading (~40K instead of ~20K, M44), so +S
adds only the DEFINITIONS the named file uses: the parent classes first, then
the imported classes and functions, the most used first. Each one is a line
range (one class or one function), and a token cap per side keeps the cost small.

Made by code, no model. Python files only: a notebook or a Go file is read
whole when it is named, and gets no slices (the study measured Python only).

    definition_slices(files, named, cap_tokens) -> (Slice, ...)
"""

from __future__ import annotations

import ast
from collections import Counter
from collections.abc import Collection, Mapping
from typing import NamedTuple

from labpilot.tokens import estimate_tokens

SLICE_TOKENS = 8_000  # the cap of one side (M44: +S at 8K beat +X at ~20K)
MAX_HOPS = 2  # how many re-exports (`from .x import name`) are followed

_DEFINITION = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)


class Slice(NamedTuple):
    source: str
    start: int  # first line, counted from 1
    end: int  # last line, included
    tokens: int


def _tree(files: Mapping[str, str], source: str) -> ast.Module | None:
    if not source.lower().endswith(".py") or source not in files:
        return None
    try:
        return ast.parse(files[source])
    except SyntaxError:
        return None


def resolve(
    source: str, module: str | None, level: int, sources: Collection[str]
) -> str | None:
    """The stored file an import points to, or None (a library, not this side).

    `from .base import X` in `pkg/train.py` points to `pkg/base.py` or to
    `pkg/base/__init__.py`. An absolute import (`from pkg.base import X`) may
    match a file at any depth, because an upload often starts one folder up.
    """
    parts = module.split(".") if module else []
    if level:
        folder = source.split("/")[:-1]
        folder = folder[: len(folder) - (level - 1)] if level > 1 else folder
        wanted = "/".join(folder + parts)
    else:
        wanted = "/".join(parts)
    if not wanted:
        return None
    for candidate in sources:
        for ending in (f"{wanted}.py", f"{wanted}/__init__.py"):
            if candidate == ending or candidate.endswith("/" + ending):
                return candidate
    return None


def _definitions(tree: ast.Module) -> dict[str, tuple[int, int]]:
    return {
        node.name: (node.lineno, node.end_lineno or node.lineno)
        for node in tree.body
        if isinstance(node, _DEFINITION)
    }


def _origin(
    files: Mapping[str, str], source: str, name: str, hops: int = 0
) -> tuple[str, int, int] | None:
    """Where `name` is defined: its file and lines, following re-exports."""
    tree = _tree(files, source)
    if tree is None:
        return None
    found = _definitions(tree).get(name)
    if found:
        return source, found[0], found[1]
    if hops >= MAX_HOPS:
        return None
    for node in tree.body:
        if not isinstance(node, ast.ImportFrom):
            continue
        for alias in node.names:
            if (alias.asname or alias.name) == name:
                target = resolve(source, node.module, node.level, files.keys())
                if target and target != source:
                    return _origin(files, target, alias.name, hops + 1)
    return None


def _parent_name(base: ast.expr) -> str:
    return ast.unparse(base).split("[")[0].split(".")[-1]


def wanted(files: Mapping[str, str], source: str) -> list[tuple[str, int, int]]:
    """The definitions `source` imports from its own side, in reading order:
    parent classes first, then by how often the file uses the name."""
    tree = _tree(files, source)
    if tree is None:
        return []
    imported: dict[str, tuple[str, str]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            target = resolve(source, node.module, node.level, files.keys())
            if target and target != source:
                for alias in node.names:
                    imported[alias.asname or alias.name] = (target, alias.name)
    if not imported:
        return []
    parents = [
        _parent_name(base)
        for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef)
        for base in node.bases
    ]
    uses = Counter(
        node.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Name) and node.id in imported
    )
    order = [p for p in parents if p in imported]
    order += [name for name, _ in uses.most_common()]
    out: list[tuple[str, int, int]] = []
    for local in dict.fromkeys(order):
        target, real = imported[local]
        hit = _origin(files, target, real)
        if hit and hit not in out:
            out.append(hit)
    return out


def _cost(text: str, start: int, end: int) -> int:
    return estimate_tokens("\n".join(text.split("\n")[start - 1 : end]))


def definition_slices(
    files: Mapping[str, str],
    named: Collection[str],
    cap_tokens: int = SLICE_TOKENS,
) -> tuple[Slice, ...]:
    """The slices of ONE side for its named files, under `cap_tokens` in all.

    A slice inside a named file is skipped (that file is read whole), and so is
    one inside a slice already taken. A slice that does not fit is skipped, and a
    smaller one after it may still fit.
    """
    out: list[Slice] = []
    used = 0
    for source in sorted(named):
        for target, start, end in wanted(files, source):
            if target in named:
                continue
            inside = any(
                s.source == target and s.start <= start and end <= s.end for s in out
            )
            if inside:
                continue
            tokens = _cost(files[target], start, end)
            if used + tokens > cap_tokens:
                continue
            out.append(Slice(target, start, end, tokens))
            used += tokens
    return tuple(out)
