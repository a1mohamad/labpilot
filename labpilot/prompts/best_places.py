"""Which files, and which pieces of them, must be read first? One yes / no for each."""

from __future__ import annotations

from collections.abc import Sequence

# Measured as they stand here. Change a wording only together with this number.
BEST_PLACES_VERSION = 1

MUST_READ = "Must piece {n} be read to answer the question?"
_RULE = (
    "A piece must be read when it does the thing that the question is about, or when "
    "it sets a value or a rule that this thing uses. A piece about another subject, or "
    "one that only prints, loads, types or tests, need not be read."
)


def best_places_text(question: str, pieces: Sequence[tuple[str, str]]) -> str:
    """`pieces`: the name of each piece and the start of its code."""
    shown = "\n\n".join(
        f"=== PIECE {n} ===\n{name}\n{code}" for n, (name, code) in enumerate(pieces)
    )
    return f"The question of the person: {question}\n\n{_RULE}\n\n{shown}"


MUST_READ_FILE = "Must file {n} be read to answer the question?"
_FILE_RULE = (
    "A file must be read when it does the thing that the question is about, or when it "
    "sets a value or a rule that this thing uses. A file about another subject, or one "
    "that only prints, loads, types or tests, need not be read."
)
# How much of the list of its functions and classes stands for a file.
NAMES_CHARS = 500


def best_files_text(question: str, files: Sequence[tuple[str, Sequence[str]]]) -> str:
    """`files`: the path of each file and the names of what is in it."""
    shown = "\n\n".join(
        f"=== FILE {n} ===\n{path}\n{', '.join(names)[:NAMES_CHARS]}"
        for n, (path, names) in enumerate(files)
    )
    return f"The question of the person: {question}\n\n{_FILE_RULE}\n\n{shown}"
