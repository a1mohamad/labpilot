"""What the files of a work SET and DEFINE, read by code: settings and public names.

The match table and the one-side lists (prompts/match.py) compare them between A and
B, and the links (links.py) show the value of a setting that a piece uses. Python and
notebooks (cell by cell, magic lines and outputs removed) are read with `ast`, Go and
Rust with patterns, and config files (YAML, TOML, INI, JSON) line by line. A setting
is a literal value only (a number, a string, a boolean, a small tuple): a name or a
call is not a value.
"""

from __future__ import annotations

import ast
import re

from labpilot.ingest import CELL_MARK, without_outputs

# (owner, name, value, line)
Setting = tuple[str, str, str, int]

CONFIG_SUFFIXES = (".yaml", ".yml", ".toml", ".ini", ".cfg", ".json")

_LITERAL = (
    ast.Constant,
    ast.UnaryOp,
    ast.BinOp,
    ast.Tuple,
    ast.List,
    ast.operator,
    ast.unaryop,
    ast.Load,
)


def _literal(node: ast.AST | None) -> str | None:
    """A literal value as text (numbers, strings, booleans, None, small tuples and
    lists, -x, 2**20), else None: a name or a call is not a setting value."""
    if node is None or not isinstance(node, _LITERAL[:5]):
        return None
    if not all(isinstance(n, _LITERAL) for n in ast.walk(node)):
        return None
    text = ast.unparse(node)
    return text if len(text) <= 40 else None


def _python_settings(code: str, shift: int = 0) -> list[Setting]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    out: list[Setting] = []

    def defaults(fn: ast.FunctionDef | ast.AsyncFunctionDef, owner: str) -> None:
        args = fn.args
        positional = args.posonlyargs + args.args
        with_default = positional[len(positional) - len(args.defaults) :]
        pairs = [*zip(with_default, args.defaults, strict=True)]
        pairs += [*zip(args.kwonlyargs, args.kw_defaults, strict=True)]
        for arg, default in pairs:
            value = _literal(default)
            if value is not None:
                # The line of the VALUE: "def f(" shows nothing that can be quoted.
                out.append((owner, arg.arg, value, default.lineno + shift))

    def assigns(body: list[ast.stmt], owner: str) -> None:
        for node in body:
            target: ast.AST | None = None
            value_node: ast.AST | None = None
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                target, value_node = node.targets[0], node.value
            elif isinstance(node, ast.AnnAssign):
                target, value_node = node.target, node.value
            if not isinstance(target, (ast.Name, ast.Attribute)):
                continue
            value = _literal(value_node)
            if value is not None:
                name = ast.unparse(target).split(".")[-1]
                out.append((owner, name, value, node.lineno + shift))

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            assigns(node.body, node.name)
            for member in node.body:
                if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    defaults(member, f"{node.name}.{member.name}")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr != "add_argument":
                continue
            names = [
                a.value
                for a in node.args
                if isinstance(a, ast.Constant) and isinstance(a.value, str)
            ]
            given = [k.value for k in node.keywords if k.arg == "default"]
            value = _literal(given[0]) if given else None
            if names and value is not None:
                name = names[-1].lstrip("-")
                out.append(("argparse", name, value, given[0].lineno + shift))
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defaults(node, node.name)
    assigns(tree.body, "module")
    return out


def _cells(text: str) -> list[tuple[int, str]]:
    """The code cells of a stored notebook: (line before the cell's code, its code),
    magic lines and outputs removed."""
    out: list[tuple[int, list[str]]] = []
    code = False
    for number, line in enumerate(without_outputs(text).split("\n"), start=1):
        mark = CELL_MARK.match(line)
        if mark:
            code = mark.group(2) == "code"
            if code:
                out.append((number, []))
        elif code and out:
            magic = line.lstrip().startswith(("!", "%"))
            out[-1][1].append("" if magic else line)
    return [(first, "\n".join(lines)) for first, lines in out]


GO_CONST = re.compile(
    r"(?m)^(?:pub )?(?:const|var|static)\s+(\w+)[^=\n]*=\s*([-\w.\"']{1,40})\s*;?\s*$"
)
GO_BLOCK = re.compile(r"(?ms)^(?:const|var) \((.*?)^\)")
GO_BLOCK_ITEM = re.compile(r"(?m)^\t(\w+)[^=\n]*=\s*([-\w.\"']{1,40})\s*$")


def _go_settings(text: str) -> list[Setting]:
    """Top-level constants only: `const x = v`, `var x = v`, a `const ( ... )`."""
    out = [
        ("module", m[1], m[2], text.count("\n", 0, m.start()) + 1)
        for m in GO_CONST.finditer(text)
    ]
    for block in GO_BLOCK.finditer(text):
        for m in GO_BLOCK_ITEM.finditer(block[1]):
            line = text.count("\n", 0, block.start(1) + m.start()) + 1
            out.append(("module", m[1], m[2], line))
    return out


_CONFIG_LINE = re.compile(
    r"""^(\s*)(?:-\s+)?["']?([A-Za-z_][\w.\-]*)["']?\s*[:=]\s*(.*?)\s*,?\s*$"""
)
_SECTION = re.compile(r"^\s*\[+([^\]]+)\]+\s*$")


def is_config(source: str) -> bool:
    return source.lower().endswith(CONFIG_SUFFIXES)


def _config_value(raw: str) -> str | None:
    """One value on one line, without its comment; None for a block that opens."""
    value = re.split(r"\s#", raw)[0].strip()
    if not value or value[0] in "{[&*|>" and value[-1] not in "}]":
        return None
    return value if len(value) <= 40 else None


def _config_settings(text: str) -> list[Setting]:
    """`key: value` and `key = value` lines, each owned by the key or the [section]
    above it. A small reader on purpose: no YAML package, and a half-valid file
    still gives its settings."""
    out: list[Setting] = []
    owners: list[tuple[int, str]] = []
    section = ""
    for number, line in enumerate(text.split("\n"), start=1):
        if not line.strip() or line.lstrip().startswith(("#", ";", "//")):
            continue
        found = _SECTION.match(line)
        if found:
            section = found[1].strip()
            continue
        hit = _CONFIG_LINE.match(line)
        if hit is None:
            continue
        indent = len(hit[1])
        owners = [owner for owner in owners if owner[0] < indent]
        value = _config_value(hit[3])
        if value is None:
            owners.append((indent, hit[2]))
        else:
            owner = owners[-1][1] if owners else section or "module"
            out.append((owner, hit[2], value, number))
    return out


def settings_of(source: str, text: str) -> list[Setting]:
    lower = source.lower()
    if is_config(source):
        return _config_settings(text)
    if lower.endswith(".py"):
        return _python_settings(text)
    if lower.endswith(".ipynb"):
        cells = _cells(text)
        return [s for first, code in cells for s in _python_settings(code, first)]
    if lower.endswith((".go", ".rs")):
        return _go_settings(text)
    return []


def _python_names(code: str) -> list[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    out: list[str] = []
    for node in tree.body:
        named = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        if isinstance(node, named) and not node.name.startswith("_"):
            out.append(node.name)
        if isinstance(node, ast.ClassDef):
            out += [
                m.name
                for m in node.body
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
                and not m.name.startswith("_")
            ]
    out += [n for _, n, _, _ in _python_settings(code) if not n.startswith("_")]
    return list(dict.fromkeys(out))


GO_NAMES = (
    re.compile(r"(?m)^func (?:\([^)]*\) )?([A-Z]\w*)\("),
    re.compile(r"(?m)^type ([A-Z]\w*)"),
    re.compile(r"(?m)^\t([A-Z]\w*)\s+[\w.*\[\]]+"),
)


def names_of(source: str, text: str) -> list[str]:
    """The public names of one file."""
    lower = source.lower()
    if lower.endswith(".py"):
        return _python_names(text)
    if lower.endswith(".ipynb"):
        found = [n for _, code in _cells(text) for n in _python_names(code)]
        return list(dict.fromkeys(found))
    if lower.endswith((".go", ".rs")):
        found = [m[1] for pattern in GO_NAMES for m in pattern.finditer(text)]
        return list(dict.fromkeys(found))
    return []
