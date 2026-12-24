"""The text of each stored file, rebuilt from its chunks (slice 12, D151 and D155).

The database keeps the chunks of a file, not the file. A chunk's text is a
verbatim slice of the lines it cites (`start_line` to `end_line`), and chunks may
overlap, so every line is put back at its own number. A line no chunk holds stays
empty, so the line numbers of the rebuilt text are the stored ones.

A notebook is stored as text: a mark line per cell (`# %% cell 3 [code]`), its
source, and its outputs after `# --- output ---`. A comparison reads the code,
not the outputs: one notebook pair was ~174,000 tokens with its outputs (M47).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence

from labpilot.ingest._notebook import CELL_MARK, OUTPUT_SEPARATOR
from labpilot.ingest.contracts import Chunk

# The files a code card, a match table or +S can read. Everything else (a paper,
# a text, a markdown file) is prose.
CODE_SUFFIXES = (".py", ".ipynb", ".go", ".rs")


def is_code(source: str) -> bool:
    return source.lower().endswith(CODE_SUFFIXES)


def file_texts(chunks: Iterable[Chunk]) -> dict[str, str]:
    """Each source's text, rebuilt line by line from its chunks, in first-seen order.

    Only for a work that was stored before its whole texts were kept. The splitter cuts
    the spaces off the first line of a piece (and sometimes the end off its last line),
    so a line that two chunks hold is taken from the one that has more of it.
    """
    lines: dict[str, dict[int, str]] = {}
    for chunk in chunks:
        own = lines.setdefault(chunk.source, {})
        texts = chunk.text.split("\n")
        if chunk.source.lower().endswith(".py"):
            texts[0] = " " * _lost_indent(texts) + texts[0]
        for offset, line in enumerate(texts):
            number = chunk.start_line + offset
            if number > chunk.end_line:
                break
            if len(line) > len(own.get(number, "")) or number not in own:
                own[number] = line
    return {
        source: "\n".join(numbered.get(n, "") for n in range(1, max(numbered) + 1))
        for source, numbered in lines.items()
        if numbered
    }


def _lost_indent(lines: Sequence[str]) -> int:
    """How many spaces the first line of a Python chunk has lost: read from the lines
    after it. Without this a method starts at column 0, the file does not parse, and a
    model reported exactly that as a bug (2026-12-25)."""
    first, rest = lines[0], [line for line in lines[1:] if line.strip()]
    if not first.strip() or first[0].isspace() or not rest:
        return 0
    after = _indent(rest[0])
    code = first.split("  #")[0].rstrip()
    if code.endswith(("(", "[", "{", ",")):  # it ends where its bracket closes
        for line in rest:
            if _indent(line) < after:
                return _indent(line)
    if code.endswith((":", "(", "[", "{", ",")):
        return max(after - INDENT, 0)
    return after


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


# One level of Python code.
INDENT = 4
# More empty lines than this between two chunks of a file are not a gap of style.
STYLE_GAP = 4


def missing_lines(chunks: Iterable[Chunk]) -> int:
    """How many lines of these files no chunk holds, small gaps not counted.

    An upload stores a piece that stands in two files once, so the other file has a
    hole. The first line of a file may be missing in the same way.
    """
    spans: dict[str, list[tuple[int, int]]] = {}
    for chunk in chunks:
        spans.setdefault(chunk.source, []).append((chunk.start_line, chunk.end_line))
    missing = 0
    for held in spans.values():
        reached = 0
        for start, end in sorted(held):
            gap = start - reached - 1
            missing += gap if gap > STYLE_GAP else 0
            reached = max(reached, end)
    return missing


# The colours of a terminal, and the bar of a progress line.
_COLOUR = re.compile(r"\x1b\[[\d;]*[A-Za-z]")
_BAR = re.compile(r"[\u2500-\u259f]{2,} ?|\[?=+>?\.*\] ?")


def readable_outputs(text: str) -> str:
    """The text of a notebook without the colour codes and the progress bars of its
    outputs. The lines keep their numbers. (A model that had to list the numbers of such
    a log gave an empty answer after a minute, two times, 2026-12-25.)"""
    lines, in_output = text.split("\n"), False
    for n, line in enumerate(lines):
        if CELL_MARK.match(line):
            in_output = False
        elif line.strip() == OUTPUT_SEPARATOR:
            in_output = True
        elif in_output:
            lines[n] = _BAR.sub("", _COLOUR.sub("", line))
    return "\n".join(lines)


def without_outputs(text: str) -> str:
    """A stored notebook without its cell outputs; every other text is unchanged.

    An output block runs from its separator line to the next cell mark. Its lines
    are emptied, not removed, so the line numbers of the code stay the stored ones.
    """
    if OUTPUT_SEPARATOR not in text:
        return text
    kept: list[str] = []
    in_output = False
    for line in text.split("\n"):
        if CELL_MARK.match(line):
            in_output = False
        elif line.strip() == OUTPUT_SEPARATOR:
            in_output = True
        kept.append("" if in_output else line)
    return "\n".join(kept)
