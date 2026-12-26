"""The question that a decision model answers for every piece the search found."""

from __future__ import annotations

from collections.abc import Sequence

# Measured as it stands here (M103): a cutoff and a place in the chain belong to it.
SEARCH_ORDER_VERSION = 1
HAS_THE_ANSWER = (
    "Does piece {n} itself contain what answers the question of the person?"
)
HAS_THE_ANSWER_YES = "The lines that answer it stand in this piece."
HAS_THE_ANSWER_NO = "It is only about the same topic, or about something else."


def search_order_text(question: str, pieces: Sequence[str]) -> str:
    shown = "\n\n".join(f"=== PIECE {n} ===\n{text}" for n, text in enumerate(pieces))
    return f"The question of the person: {question}\n\n{shown}"
