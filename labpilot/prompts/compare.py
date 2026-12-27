"""The words of the COMPARE tool (D173, D199).

Two readings of the same pieces at the same time, each with its own job, found half
again as much as one (M84: 101 against 67.5 of 172). The wording starts from there and
adds the rules of the honest investigator: the proof first, then what differs, then
what that changes; and "nothing" is a complete answer.

A paper or a standard as A has its own two jobs: every statement of A against the code,
and what the code does that A never says (from the audit and the scan, page 29).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from labpilot.prompts.parts import Part, parts_text

# The wording below is FIXED: change it only together with this number. It is in the
# key of the saved findings.
COMPARE_VERSION = 6

# A thinking model spends tokens before it writes its list.
COMPARE_MAX_TOKENS = 14_000

COMPARE = """\
You compare two works. A is the reference. B is the person's own work. The person asks:
{question}

{shown}

YOUR JOB IN THIS READING: {job}
Another reading looks at the rest, so stay with your job.

HOW TO WORK
1. For each piece of B, find the piece of A that does the same job (the names may
   differ).
2. Compare the pair step by step, for your job. Give the last pieces the same care as
   the first ones.
3. For each difference: first copy ONE line of A and ONE line of B that show it, letter
   by letter. Then say what is different. Then say how that changes the result of the
   work.

WHAT IS A DIFFERENCE
- Both sides do the thing, but in another way; or one side does it and the other never
  does.
- NOT a difference: another name for the same value; the same computation written in
  another form or order; a value that is set again later to the same thing; the
  framework, logging, messages, comments, types. Calculate before you decide: "decay
  0.9" and "1 - 0.1" are the same.
- Only what the code below shows. Never write about code that you do not see. When one
  side seems to lack a step, give in "look_for" the exact name or words to search in ALL
  of that side.

THE EFFECT, for the question of the person
- "changes": the result is different because of it, and you can say how;
- "may change": it can matter, but it depends on something you do not see, or it only
  happens with an option that is off by default (name the option in "how");
- "changes nothing": true, but no result moves.

If the two sides do the same thing here, return an empty list. That is a complete and
good answer: many works are faithful copies, and an invented difference harms the person
more than a missing one.
{found}
=== A: THE REFERENCE ===
{a}

=== B: THE PERSON'S WORK ===
{b}

Call list_differences once, with at most 15 differences, the one that matters most for
the question first. Never list a thing that both sides do in the same way."""

_SETTINGS = """\
only SETTINGS. Go through every parameter, constant, default value, size and limit of
the pieces, one by one, first those of A, then those of B, and find each one whose VALUE
differs."""
_BEHAVIOUR = """\
only BEHAVIOUR, not default values. What is computed and by which formula, on which
data, in which order, how often it runs, when it stops or is skipped, what happens at
the first step, at a limit or at the end, what is checked, and what only ONE side
does."""
_STATEMENTS = """\
A is a text (a paper, a standard). Take EVERY statement of A that says how the work must
be done: a value, a formula, a step, an order, a rule, a way of measuring. For each one,
look at what the code of B really does, and report the ones where B does it in another
way or never does it. A statement that only describes or defines something is not a
rule."""
_UNSAID = """\
A is a text (a paper, a standard). Read B line by line and report what B DOES that A
never says and that can move the result: something is masked, dropped, capped, added,
reused or measured in a way that A does not describe. For these, A has no line: leave
a_piece and a_line out and set missing_in to "A"."""


@dataclass(frozen=True, slots=True)
class Reading:
    """One of the two jobs that run at the same time."""

    name: str
    job: str


CODE_READINGS = (Reading("settings", _SETTINGS), Reading("behaviour", _BEHAVIOUR))
TEXT_READINGS = (Reading("statements", _STATEMENTS), Reading("unsaid", _UNSAID))

ALL_SHOWN = "Below is ALL the code and text of A and of B."
SOME_SHOWN = (
    "Below are the pieces of A and of B that were chosen for this question. Both works "
    "have more code that you do not see."
)


def readings_for(a_is_text: bool) -> tuple[Reading, ...]:
    return TEXT_READINGS if a_is_text else CODE_READINGS


def build_compare_prompt(
    question: str,
    a: Sequence[Part],
    b: Sequence[Part],
    reading: Reading,
    *,
    whole: bool,
    found_by_code: str = "",
) -> str:
    """`found_by_code`: the settings that differ, the names of one side only, the
    changed places of a copied file. They are candidates, never findings."""
    if not question.strip():
        raise ValueError("a comparison needs the question")
    hints = ""
    if found_by_code.strip():
        hints = (
            "\n=== FOUND BY CODE ===\n"
            "These lines are copied from the files, so they are true, also when their "
            "place is not among the pieces. Report every one that can move the result "
            "and belongs to your job, and quote its line. What code cannot know: two "
            "equal names may mean different things; leave such a pair out.\n"
            f"{found_by_code.strip()}\n"
        )
    return COMPARE.format(
        question=question.strip(),
        shown=ALL_SHOWN if whole else SOME_SHOWN,
        job=reading.job,
        found=hints,
        a=parts_text(a, "A"),
        b=parts_text(b, "B"),
    )
