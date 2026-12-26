"""The words of the two decisions at the start of a question (D171, D182).

CLEAR? reads the user's own words. DECIDE reads the clear question: does it need the
files, which side is it about, and what does the person want?

A decision model is asked in another way than a chat model (Google's guide): one narrow
question for each decision, each option with its meaning, positive words, and only the
text the decision needs. It never sees the names of the questions. The same options are
the answer list of the normal model that decides when no decision model can.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

# Change the wording only together with the number: a saved decision and a cutoff
# belong to one wording.
DECIDE_VERSION = 2
CLEAR_VERSION = 1
ALONE_VERSION = 1

# What a person can want. The names are used in code (agent/need.py).
WANTS: dict[str, str] = {
    "differ": "to know what is different between A and B, or why the results of B "
    "differ from A or are worse than A",
    "bugs": "to know whether a work is correct: is there a bug, a mistake, something "
    "wrong, or why it fails",
    "explain": "to understand something: how it works, what it does, or where it is "
    "in the work",
    "check": "one small fact: the value of a setting, or a yes or no about one named "
    "thing",
    "results": "to judge the reported numbers: scores, losses, the best epoch, which "
    "result is better, are the numbers comparable",
    "improve": "advice: what to change, fix or try next",
}

SIDES: dict[str, str] = {
    "AB": "about both works: a comparison, a difference, or something asked of both",
    "A": "only about A, the reference: the paper, the standard, the reference code",
    "B": "only about B, the person's own work: my code, my notebook, my script",
}

NEEDS_FILES = (
    "Is this question about the uploaded work (its code, text, settings, behaviour or "
    "results)?"
)
NEEDS_FILES_YES = "It can only be answered well by reading the uploaded work."
NEEDS_FILES_NO = (
    "It is a general question about programming or machine learning, a greeting, "
    "thanks, or a question about the assistant or about its last answer."
)
ABOUT = "Which of the two uploaded works is the question about?"
WANT = "What does the person want with the question?"
EVERYTHING = (
    "Does the person ask to LIST all bugs or all differences, with none left out?"
)
EVERYTHING_YES = (
    'It asks for a list and says all, every or complete: "find all bugs", "list every '
    'difference".'
)
EVERYTHING_NO = (
    "It asks why, how, whether something is correct, for an explanation, for advice, "
    "what matters most or what to do first, even when it covers the whole work."
)

CLEAR = "Is the question of the person clear enough to start searching the work?"
CLEAR_YES = (
    "It says what the person wants AND names the part, the file, the setting, the "
    "section, or the sides with the kinds of things to check, and it can be understood "
    "without the earlier chat."
)
CLEAR_NO = (
    'It has only words like "different" or "worse", a number, a behaviour, "check '
    'everything", a pointing word (this, that, it), a word that fits several parts, '
    "several wishes mixed, a name that is not in the work, or it needs the earlier "
    "chat."
)

# Does a later question of a chat point back ("and the timeout?")? Then only a model
# that reads the chat can say what it means. Measured as it stands here (M109).
ALONE = "Can a reader who sees only the new question know what it is about?"
ALONE_YES = "The new question itself names its subject."
ALONE_NO = (
    "It points back to the chat (it, that, the second one, and ...?), or it leaves out "
    "its subject."
)
# How many earlier questions, and how much of each, this small question reads.
EARLIER_SHOWN = 4
EARLIER_CHARS = 300


def later_text(question: str, history: Sequence[str]) -> str:
    earlier = "\n".join(f"- {q[:EARLIER_CHARS]}" for q in history[-EARLIER_SHOWN:])
    return (
        f"Earlier questions of this chat:\n{earlier}\n\n"
        f"The new question:\n{question.strip()}"
    )


# The first words of a summary say what the work is.
WORK_WORDS = 45

_UPLOADED = {
    "AB": "Two works are uploaded. A is the reference (a paper, a standard or code the "
    "person trusts). B is the person's own work.",
    "A": "One work is uploaded: A, the reference (a paper, a standard or code).",
    "B": "One work is uploaded: B, the person's own work.",
}


def uploaded(sides: Sequence[str]) -> str:
    return _UPLOADED["".join(sorted(sides))]


def decide_text(
    question: str, sides: Sequence[str], about: Mapping[str, str] | None = None
) -> str:
    """What a decision reads: the situation, one line about each work, the question.

    `about` gives the summary of a side; only its first words are sent. Without them
    "How does DDPG work?" looks like a general question, also when the work is a
    collection of such algorithms.
    """
    lines = [uploaded(sides)]
    for side in sides:
        words = " ".join((about or {}).get(side, "").split()).split(" ")
        if words != [""]:
            lines.append(f"{side} is: {' '.join(words[:WORK_WORDS])}")
    return "\n".join(lines) + f"\n\nThe question of the person:\n{question.strip()}"


# Is a new look needed, or do the notes of this chat answer the question? Asked only
# when there are notes.
SAVED = "Do these notes and the last answer already hold what the question asks for?"
SAVED_YES = (
    "The question asks to explain, repeat, shorten, sort or choose between points that "
    "the notes or the last answer already name."
)
SAVED_NO = (
    "The question asks about something that they do not name, wants more or other "
    "findings, or doubts them and wants a new check."
)
# What of the last answer such a decision reads.
SAVED_ANSWER_CHARS = 4_000


def saved_text(question: str, notes: str, last_answer: str) -> str:
    return (
        f"The notes of the earlier questions in this chat:\n{notes.strip() or '(none)'}"
        f"\n\nThe last answer:\n{last_answer.strip()[:SAVED_ANSWER_CHARS] or '(none)'}"
        f"\n\nThe new question of the person:\n{question.strip()}"
    )


DECIDE_MAX_TOKENS = 2_000


def build_decide_prompt(text: str, sides: Sequence[str]) -> str:
    """The same decisions, asked to a normal model in one call."""
    wants = "\n".join(f'  "{name}": {meaning}' for name, meaning in WANTS.items())
    blocks = [
        "Decide what a question needs. Do not answer the question.",
        text,
        f"files: {NEEDS_FILES} true: {NEEDS_FILES_YES} false: {NEEDS_FILES_NO} When "
        "you are not sure: true.",
    ]
    if len(sides) == 2:
        about = "\n".join(f'  "{name}": {meaning}' for name, meaning in SIDES.items())
        blocks.append(f'about: {ABOUT} When you are not sure: "AB".\n{about}')
    blocks += [
        f"wants: {WANT}\n{wants}",
        f"everything: {EVERYTHING} true: {EVERYTHING_YES} false: {EVERYTHING_NO}",
        "Call decide_need once.",
    ]
    return "\n\n".join(blocks)
