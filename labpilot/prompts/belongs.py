"""The question that a decision model answers for every finding: does it belong to what
the person asked? It sorts, and it never throws a finding out."""

from __future__ import annotations

from collections.abc import Sequence

# Measured as it stands here: a cutoff and a place in the chain belong to it.
BELONGS_VERSION = 1
BELONGS = "Does finding {n} help to answer the question of the person?"
BELONGS_YES = (
    "It is a cause, a part or a condition of what the person asks about, or it changes "
    "the answer."
)
BELONGS_NO = (
    "It is about another part of the work, or about another problem than the one that "
    "the person asks about."
)


def belongs_text(question: str, findings: Sequence[str]) -> str:
    shown = "\n".join(f"{n}. {text}" for n, text in enumerate(findings))
    head = f"The question of the person:\n{question}"
    return f"{head}\n\nFindings about their work:\n{shown}"
