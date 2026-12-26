"""Which pieces of a big work must be read first? One yes / no for each piece (M110)."""

from __future__ import annotations

from collections.abc import Sequence

# Measured as it stands here. Change the wording only together with this number.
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
