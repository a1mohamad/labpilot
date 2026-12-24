"""The UNITED ITEM of one side, U2 (slice 12: D151, D153, D155). Made by code.

One piece in place of the outline, the code cards and the folder tree:
  code   the folders with their size; under each folder its files, every file
         line starting with its FULL path (so a model can copy it); under each
         file what it defines with line numbers (classes, their methods,
         functions with EVERY default argument) and its settings with values
         and lines. Python and notebooks (cell by cell, magic lines and outputs
         removed) are read with `ast`; Go and Rust with patterns.
  paper  its section titles with their lines and, under each section, the
         claims found in it.
The agent reads it to choose its first places; the rewrite of a question reads it too.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Mapping, Sequence

from labpilot.ingest import CELL_MARK, is_text_side, without_outputs
from labpilot.tokens import estimate_tokens

UNITED_VERSION = 1

MAX_TOP = 30  # definitions listed per file
MAX_METHODS = 12  # methods listed per class (the constructor always)
MAX_SETTINGS = 40  # settings listed per file or class
MAX_DEFAULTS = 60  # default arguments listed per function
MAX_CELLS = 90  # notebook cells listed per notebook

# A claim placed in a paper: (text, source, start line, end line).
PlacedClaim = tuple[str, str, int, int]

_SIMPLE = (
    ast.Constant,
    ast.UnaryOp,
    ast.BinOp,
    ast.Tuple,
    ast.List,
    ast.Name,
    ast.Attribute,
    ast.Dict,
    ast.Set,
)
_FUNCTION = (ast.FunctionDef, ast.AsyncFunctionDef)


def _value(node: ast.AST, limit: int = 40) -> str:
    try:
        text = ast.unparse(node)
    except Exception:  # noqa: BLE001 - an odd node is shown as "?", never fatal
        return "?"
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _simple(node: ast.AST) -> bool:
    return isinstance(node, _SIMPLE) and len(_value(node, 200)) <= 60


def _defaults(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    args = fn.args
    positional = args.posonlyargs + args.args
    with_default = positional[len(positional) - len(args.defaults) :]
    pairs = zip(with_default, args.defaults, strict=True)
    out = [f"{a.arg}={_value(d, 30)}" for a, d in pairs]
    out += [
        f"{a.arg}={_value(d, 30)}"
        for a, d in zip(args.kwonlyargs, args.kw_defaults, strict=True)
        if d is not None
    ]
    return out


def _function_line(fn: ast.FunctionDef | ast.AsyncFunctionDef, indent: str) -> str:
    found = _defaults(fn)
    shown = ", ".join(found[:MAX_DEFAULTS])
    if len(found) > MAX_DEFAULTS:
        shown += ", ..."
    return f"{indent}L{fn.lineno}-{fn.end_lineno} def {fn.name}({shown})"


def _setting(line: int, prefix: str, target: ast.AST, value: ast.AST) -> str:
    return f"L{line} {prefix}{_value(target, 30)}={_value(value)}"


def _settings(body: Sequence[ast.stmt], prefix: str = "") -> list[str]:
    out: list[str] = []
    for node in body:
        if isinstance(node, ast.Assign) and _simple(node.value):
            target = node.targets[0]
            if isinstance(target, (ast.Name, ast.Attribute)):
                out.append(_setting(node.lineno, prefix, target, node.value))
        elif (
            isinstance(node, ast.AnnAssign)
            and node.value is not None
            and _simple(node.value)
        ):
            out.append(_setting(node.lineno, prefix, node.target, node.value))
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            keywords = [
                f"{k.arg}={_value(k.value, 25)}"
                for k in node.value.keywords
                if k.arg and _simple(k.value)
            ]
            if keywords:
                call = _value(node.value.func, 25)
                out.append(f"L{node.lineno} {call}({', '.join(keywords[:5])})")
    return out


def python_lines(tree: ast.Module, indent: str) -> list[str]:
    """What a module defines and sets, with its lines."""
    out: list[str] = []
    module_settings: list[str] = []
    for node in tree.body:
        if isinstance(node, _FUNCTION):
            out.append(_function_line(node, indent))
        elif isinstance(node, ast.ClassDef):
            bases = ", ".join(_value(b, 30) for b in node.bases)
            named = f"{node.name}({bases})" if bases else node.name
            out.append(f"{indent}L{node.lineno}-{node.end_lineno} class {named}")
            methods = [m for m in node.body if isinstance(m, _FUNCTION)]
            shown = [m for m in methods if m.name == "__init__"]
            shown += [m for m in methods if not m.name.startswith("__")][:MAX_METHODS]
            out += [_function_line(m, indent + "  ") for m in shown]
            own = _settings(node.body, prefix=f"{node.name}.")
            if own:
                out.append(f"{indent}  settings: {'; '.join(own[:MAX_SETTINGS])}")
        else:
            module_settings += _settings([node])
    out = out[:MAX_TOP]
    if module_settings:
        out.append(f"{indent}settings: {'; '.join(module_settings[:MAX_SETTINGS])}")
    return out


def _without_magic(lines: Sequence[str]) -> str:
    return "\n".join("" if ln.lstrip().startswith(("!", "%")) else ln for ln in lines)


def notebook_lines(text: str, indent: str) -> list[str]:
    """A stored notebook, cell by cell: what each code cell defines and sets."""
    out: list[str] = []
    # (cell number, first stored line, its code lines; None for a markdown cell)
    cells: list[tuple[int, int, list[str] | None]] = []
    for number, line in enumerate(without_outputs(text).split("\n"), start=1):
        mark = CELL_MARK.match(line)
        if mark:
            code: list[str] | None = [] if mark.group(2) == "code" else None
            cells.append((int(mark.group(1)), number, code))
        elif cells and cells[-1][2] is not None:
            cells[-1][2].append(line)
    for cell, first, lines in cells:
        if lines is None:
            continue
        try:
            inner = python_lines(ast.parse(_without_magic(lines)), "")
        except SyntaxError:
            continue
        if inner:
            last = first + len(lines)
            flat = " | ".join(re.sub(r"\bL\d+(?:-\d+)? ", "", x.strip()) for x in inner)
            out.append(f"{indent}cell {cell} L{first}-{last}: {flat}")
    return out[:MAX_CELLS]


def _line_of(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


GO_TYPE = re.compile(r"(?m)^type (\w+) (struct|interface|\w+)")
GO_FUNC = re.compile(r"(?m)^func (\([^)]*\) )?(\w+)\(")
GO_SETTING = re.compile(r"(?m)^(?:const|var)\s+(\w+)[^=\n(]*=\s*([^\n]{1,40})")
RUST_ITEM = re.compile(r"(?m)^\s*(?:pub(?:\([^)]*\))? )?(struct|enum|trait|fn) (\w+)")
RUST_CONST = re.compile(r"(?m)^\s*(?:pub )?const (\w+)[^=\n]*=\s*([^\n;]{1,40})")


def _settings_line(text: str, pattern: re.Pattern[str], indent: str) -> list[str]:
    found = [
        f"L{_line_of(text, m.start())} {m[1]}={m[2].strip()}"
        for m in pattern.finditer(text)
    ]
    return [f"{indent}settings: {'; '.join(found[:MAX_SETTINGS])}"] if found else []


def go_lines(text: str, indent: str) -> list[str]:
    out = [
        f"{indent}L{_line_of(text, m.start())} type {m[1]} {m[2]}"
        for m in GO_TYPE.finditer(text)
    ]
    for m in GO_FUNC.finditer(text):
        receiver = m[1].strip("() ").split()[-1].strip("*") + "." if m[1] else ""
        out.append(f"{indent}L{_line_of(text, m.start())} func {receiver}{m[2]}")
    return out[: MAX_TOP * 2] + _settings_line(text, GO_SETTING, indent)


def rust_lines(text: str, indent: str) -> list[str]:
    out = [
        f"{indent}L{_line_of(text, m.start())} {m[1]} {m[2]}"
        for m in RUST_ITEM.finditer(text)
    ]
    return out[: MAX_TOP * 2] + _settings_line(text, RUST_CONST, indent)


HEADING = re.compile(
    r"(?m)^(#{1,4} .{2,90}|\s{0,3}\d{1,2}(?:\.\d{1,2}){0,3}\.?\s{1,3}[A-Z][^\n]{2,80})$"
)


def headings(text: str) -> list[tuple[int, str]]:
    """Section titles with their lines: markdown headings or numbered titles. A
    line of a table of contents (dots) or a sentence is not a title."""
    found: list[tuple[int, str]] = []
    for m in HEADING.finditer(text):
        title = m[1].strip()
        sentence = title.endswith((".", ",", ";")) and not title.startswith("#")
        if "...." in title or sentence:
            continue
        found.append((_line_of(text, m.start()), title.lstrip("# ").strip()))
    return found


def _file_lines(source: str, text: str, indent: str) -> list[str]:
    lower = source.lower()
    if lower.endswith(".py"):
        try:
            return python_lines(ast.parse(text), indent)
        except SyntaxError:
            return [f"{indent}(could not be parsed)"]
    if lower.endswith(".ipynb"):
        return notebook_lines(text, indent)
    if lower.endswith(".go"):
        return go_lines(text, indent)
    if lower.endswith(".rs"):
        return rust_lines(text, indent)
    return [f"{indent}L{n} {title[:80]}" for n, title in headings(text)[:MAX_TOP]]


def code_side(files: Mapping[str, str]) -> str:
    sizes = {src: estimate_tokens(without_outputs(txt)) for src, txt in files.items()}
    folders: dict[str, list[int]] = {}
    for source, size in sizes.items():
        parts = source.split("/")
        for depth in range(1, len(parts)):
            folders.setdefault("/".join(parts[:depth]), []).append(size)
    seen: set[str] = set()
    out: list[str] = []
    for source, text in files.items():
        parts = source.split("/")
        for depth in range(1, len(parts)):
            folder = "/".join(parts[:depth])
            if folder not in seen:
                seen.add(folder)
                count, tokens = len(folders[folder]), sum(folders[folder]) / 1000
                name = f"{'  ' * (depth - 1)}{parts[depth - 1]}/"
                out.append(f"{name}  ({count} files, {tokens:.1f}K tokens)")
        size = sizes[source] / 1000
        out.append(f"{'  ' * (len(parts) - 1)}{source}  {size:.1f}K tokens")
        out += _file_lines(source, text, "  " * len(parts))
    return "\n".join(out)


def paper_side(files: Mapping[str, str], claims: Sequence[PlacedClaim] = ()) -> str:
    out: list[str] = []
    for source, text in files.items():
        end = text.count("\n") + 1
        found = headings(text) or [(1, "(no section titles found)")]
        size = estimate_tokens(text) / 1000
        out.append(f"{source}  {size:.1f}K tokens, lines 1-{end}")
        mine = [c for c in claims if c[1] == source]
        for i, (line, title) in enumerate(found):
            stop = found[i + 1][0] - 1 if i + 1 < len(found) else end
            first = 1 if i == 0 else line  # claims before the first title go under it
            out.append(f"  L{line}-{stop} {title[:80]}")
            here = [c for c in mine if first <= c[2] <= stop]
            out += [f"    - {c[0]} (L{c[2]}-{c[3]})" for c in here]
    return "\n".join(out)


def build_united(files: Mapping[str, str], claims: Sequence[PlacedClaim] = ()) -> str:
    """U2 of one side: a paper side when text holds most of its tokens (D166).

    The same rule as the claims step, so a paper with a script beside it still
    shows its claims, and a repository with a README is still a code side.
    """
    if not files:
        return ""
    if is_text_side(files.items()):
        return paper_side(files, claims)
    return code_side(files)
