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

from collections.abc import Iterable

from labpilot.ingest._notebook import CELL_MARK, OUTPUT_SEPARATOR
from labpilot.ingest.contracts import Chunk

# The files a code card, a match table or +S can read. Everything else (a paper,
# a text, a markdown file) is prose.
CODE_SUFFIXES = (".py", ".ipynb", ".go", ".rs")


def is_code(source: str) -> bool:
    return source.lower().endswith(CODE_SUFFIXES)


def file_texts(chunks: Iterable[Chunk]) -> dict[str, str]:
    """Each source's text, rebuilt line by line from its chunks, in first-seen order."""
    lines: dict[str, dict[int, str]] = {}
    for chunk in chunks:
        own = lines.setdefault(chunk.source, {})
        for offset, line in enumerate(chunk.text.split("\n")):
            number = chunk.start_line + offset
            if number > chunk.end_line:
                break
            own.setdefault(number, line)
    return {
        source: "\n".join(numbered.get(n, "") for n in range(1, max(numbered) + 1))
        for source, numbered in lines.items()
        if numbered
    }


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
