"""The words about the STATEMENTS of a paper: which ones decide the question (a small
decision model sorts them), and the job of the reader who checks them."""

from __future__ import annotations

from collections.abc import Sequence

DEPENDS_ON = (
    "Does the answer to the question depend on whether the user's work really does "
    "what statement {n} says?"
)


def statements_text(question: str, statements: Sequence[str]) -> str:
    lines = "\n".join(f"{n}. {text}" for n, text in enumerate(statements))
    return (
        f"The question about the user's work:\n{question}\n\n"
        f"Statements of the paper that the work follows:\n{lines}"
    )


JOB = """\
Check these statements of A one by one. For each one find the line of B that decides it,
write down for yourself what this line really does with its real inputs, and only then
compare it with the statement, part by part: the input, the formula with its signs and
constants, the order, how often, on which data.
{statements}
A statement that B keeps goes into "fine" with its line. One that B does in another way
is a finding, with the line of A. A statement about something that B does not try to do
at all (another method, another measure, a part of the paper that B has no code for) is
neither of them: leave it out, unless the person asks what is missing."""


def statements_job(statements: Sequence[str]) -> str:
    return JOB.format(statements="\n".join(f"- {text}" for text in statements))
