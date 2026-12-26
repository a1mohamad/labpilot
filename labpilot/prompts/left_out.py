"""Two small questions about each proven finding, asked when the answer is written: does
the answer name it, and does it belong to the question? (a decision model, M105)"""

from __future__ import annotations

LEFT_OUT_VERSION = 1
NAMED = 'Does the answer name this finding: "{finding}"?'
NAMED_YES = (
    "The answer names the same difference or the same mistake, in any words, also only "
    "in a table or in one short line. Values and details may be missing."
)
NAMED_NO = (
    "The answer never names this point, or it speaks about another setting, function "
    "or mistake."
)
BELONGS = 'Does this finding belong to the question of the user: "{finding}"?'
BELONGS_YES = (
    "It is about the part, the method or the results that the question asks about, and "
    "it can be one of the reasons or mistakes that the user looks for."
)
BELONGS_NO = (
    "It is about another part of the work than the one the question names, or it says "
    "nothing definite, or no result of the user can depend on it."
)


def left_out_text(question: str, answer: str) -> str:
    return (
        f"The question of the user:\n{question.strip()}\n\n"
        f"The answer of the assistant:\n{answer.strip()}"
    )
