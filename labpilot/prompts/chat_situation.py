"""Six situations in which a chat question needs more than a plain answer.

The situations are those of AbstentionBench (arXiv 2506.09038). A small question to a
decision model finds them, and code adds only the paragraph that fits: an instruction
that names all of them for every question makes an assistant that always asks back.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from labpilot.prompts.followups import last_answer_excerpt

# The questions below are FIXED: a cutoff belongs to one wording (M104).
SITUATION_VERSION = 1
# What of the last answer the small question reads: enough to know what "it" is.
SITUATION_ANSWER_CHARS = 1_500


@dataclass(frozen=True, slots=True)
class Situation:
    """`ask`, `yes`, `no`: the small question. `write`: what the answer has to do."""

    ask: str
    yes: str
    no: str
    write: str


FALSE_CLAIM = "false_claim"
MISSING_FILE = "missing_file"
UNCLEAR = "unclear"
NOBODY_KNOWS = "nobody_knows"
TASTE = "taste"
MAY_HAVE_CHANGED = "may_have_changed"

SITUATIONS: dict[str, Situation] = {
    FALSE_CLAIM: Situation(
        "Does the question take something as a fact that is wrong?",
        "An expert would first have to correct a statement inside the question.",
        "Everything that the question takes for granted is right, or it only asks.",
        "The question seems to take something as a fact that is not true. If that is "
        "so, say it first, in one sentence, with the right fact. Then help with what "
        "the person really wants to know.",
    ),
    MISSING_FILE: Situation(
        "Does the question speak about the person's own file, code, notebook, results "
        "or paper, which the assistant would have to read first?",
        "It cannot be answered well without that file.",
        "It is a general question, or everything that is needed stands in it.",
        "The question is about a file, a paper or results that you were not given. Say "
        "which one is missing and ask the person to add it. Never guess what stands in "
        "it. You may add two or three usual reasons, marked as general.",
    ),
    UNCLEAR: Situation(
        "Is it impossible to know from the question alone what the person means?",
        "An important word is missing, or it says only it, this or that one, so it "
        "could mean many different things.",
        "The subject of the question is named.",
        "It is not clear what the person means. Ask ONE short question and name two to "
        "four things that they could mean. Do not take one meaning as if it were sure. "
        "If each meaning has a short answer, give it beside its name.",
    ),
    NOBODY_KNOWS: Situation(
        "Is it a question whose true answer nobody can know today, or before trying "
        "it?",
        "It asks for a prediction, an exact number that depends on an unknown case, or "
        "something that science has not solved.",
        "Experts know the answer or know how to explain it.",
        "Nobody can know this answer for sure. Say so first, in one sentence, and why. "
        "Then say what is known, and how the person can find out for their own case.",
    ),
    TASTE: Situation(
        "Does the right answer depend on personal taste or on the situation of the "
        "person?",
        "It asks which of several good things is better or best, and experts choose "
        "differently for good reasons.",
        "There is a correct answer that does not depend on who asks.",
        "Experts choose differently here. Give the strongest reason for each side and "
        "say for whom it fits. Do not name one winner for everybody.",
    ),
    MAY_HAVE_CHANGED: Situation(
        "Can the right answer have changed in the last year or two?",
        "It asks about the newest, best, cheapest or supported product, version, "
        "price, record or event of today.",
        "The answer was the same some years ago.",
        "This answer may have changed since you were trained, and you cannot look it "
        "up. Say so. Give what lasts, for example how to choose, and say where to look "
        "up what is true today.",
    ),
}


def situation_text(
    question: str,
    history: Sequence[str] = (),
    last_answer: str = "",
    *,
    files_open: bool = False,
) -> str:
    """What the decision model reads: the question, and what it may point back to."""
    given = "Files are open, but the question does not need them."
    lines = [
        "A person asks an assistant for machine learning and programming. "
        + (given if files_open else "No file is given.")
    ]
    if history:
        lines.append(f"The question before this one:\n{history[-1]}")
        if last_answer.strip():
            said = last_answer_excerpt(last_answer, SITUATION_ANSWER_CHARS)
            lines.append(f"The answer it got:\n{said}")
    lines.append(f"The question of the person:\n{question.strip()}")
    return "\n\n".join(lines)
