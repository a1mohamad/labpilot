"""The words of the BUG CHECK tool (D173, D199): two wide readings, one strict judge.

Both readings ask the three questions of the old hunt in one call (the idea, the
experiments, the code), in that order, because the hidden causes stand in the first two
and no error message shows them. One goes through everything, the other gives only the
few suspects that matter most. It may collect suspects that are not sure. The judge
sees the code again and decides; only what the judge confirms is shown as a bug.
The three questions are the measured wording of page 29 (29.7).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from labpilot.prompts.parts import Part, parts_text

# The wording below is FIXED: change it only together with this number. It is in the
# key of the saved findings.
BUG_CHECK_VERSION = 6
JUDGE_BUGS_VERSION = 6

BUG_CHECK_MAX_TOKENS = 14_000
JUDGE_BUGS_MAX_TOKENS = 8_000

_BUG_CHECK = """\
{reviewer}
{purpose}
The person asks: {question}

{shown}

First think about the work as a whole: what is it for, what data does it handle, what
should its method compute, and what does it report?

{job}

FOR EACH SUSPECT: first copy ONE line that shows it, letter by letter. Then say what is
wrong, and then what it changes in the result.
- "changes": the result is wrong because of it; "may change": only with some inputs;
  "changes nothing": wrong, but no result moves.
- You may give a suspect that you are not sure about: a judge checks each one.
- Leave out style, names, comments, types, logging, missing tests, speed, and a choice
  that the code makes on purpose and explains.

A good work has no suspects. Then return an empty list: that is a complete and good
answer.

=== THE WORK ===
{parts}

Call list_suspects once, the one that matters most first."""

_THREE_REVIEWERS = """\
You are three independent expert reviewers of the work below. Do the three reviews one
after another, each one fresh: what one review finds does not end or replace another
review."""
_THREE_REVIEWS = """\
REVIEW 1 - THE IDEA (kind "concept")
Code can run without any error and still be built on a wrong idea. Look for a choice
that defeats the purpose of the work (it removes or hides information that the task
needs, or changes the meaning of the data); a choice that an expert of the field knows
is wrong or unsafe; an algorithm that is not the one it says it is; an assumption that
is false for this data; a known pitfall of the method.

REVIEW 2 - THE EXPERIMENT AND ITS NUMBERS (kind "method" or "numbers")
Look at how the work is measured: data used twice; anything calculated on test or
validation data and used before the final score (a mean, a scale, a vocabulary, a
threshold, a choice); a metric that does not measure what is claimed; a comparison that
is not fair. Read every reported number and compare the ones that describe the same
thing.

REVIEW 3 - THE CODE AND ITS LOGIC (kind "code" or "logic")
Go through every function: what should it compute (its name, its comments, the known
formula), and does it? Compare a known formula term by term: constants, signs,
exponents, indexes, the order of the steps. Run it in your head on the first call and on
edge inputs (zero, empty, one element, the last index). Does every setting really take
effect? Do two parts that must agree really agree?"""
_THE_FEW = """\
WHAT TO LOOK FOR
- the idea (kind "concept"): a choice that defeats the purpose of the work, or that an
  expert of the field knows is wrong;
- the experiment (kind "method" or "numbers"): data used twice, something learned from
  test data, a metric or a reported number that does not say what is claimed;
- the code (kind "code" or "logic"): a formula, an index, an edge input or a setting
  that gives a wrong result.
Think only as long as you need. Give the few suspects that matter most, at most 8."""


@dataclass(frozen=True, slots=True)
class BugReading:
    """One way to ask for the bugs. The code below it is the same."""

    name: str
    reviewer: str
    job: str


# Two ways of asking name more than one: 23 and 24 of 35 facts in two runs, each way
# alone 18 to 20. The same way asked twice with another model gave nothing new (M139).
BUG_READINGS = (
    BugReading(
        "three reviews",
        _THREE_REVIEWERS,
        _THREE_REVIEWS,
    ),
    BugReading(
        "the few that matter",
        "You are an expert reviewer of the work below.",
        _THE_FEW,
    ),
)

JUDGE_BUGS = """\
You are the judge. Reviewers suspect defects in a work. They were told to give
everything they are not sure about, so many suspects are wrong. Read the code for each
suspect and decide:
- "real": the code really does this, AND it is wrong for what the work is meant to do.
  You can name an input or a situation, and the wrong result that comes out;
- "minor": the code really does this, but no result that matters moves: a message, a log
  line, a value that is only stored or printed, one step more or less in a long run, a
  case that normal use never reaches, a resource, a small speed cost;
- "intended": the code does this on purpose, or it is an accepted way to do it. When a
  thing has several accepted definitions (a mean of all or a mean of each part, a sum or
  a mean, a sample or a population) and the code computes one of them, that is
  "intended", also when its name or its comment could mean the other one, unless a line
  of the work promises exactly the other one;
- "false": the code does not do what the suspect says (a misreading), or the reason is
  wrong;
- "unclear": the code that you see is not enough to decide. Also when the suspect rests
  on how a library or a parent class behaves that is not shown: a memory of a library is
  often wrong.

FOR EACH SUSPECT, in this order:
1. "example": work ONE tiny example by hand. Take a small input that triggers the
   suspect, with real numbers when the code calculates something, and follow it to the
   LAST value that the work reports, not only to the suspicious line: what does the code
   give, and what would be right? A later step often repairs a strange one: an index
   that starts one too low is harmless when the caller adds one.
2. "reason": try to DISPROVE the suspect. Are the two results of your example the same?
   Is there a line that handles the case, a caller that never passes such a value, a
   documentation that defines it so? Then it is not real.
3. "verdict": "real" only when the code's result and the right result differ in your
   example. A defect of the idea or of the experiment (data used twice, a choice made on
   the data that is reported, information thrown away that the task needs) is real even
   when the code runs without an error; its example is what the reported number then
   means. "It is common practice" is no reason for "intended".
A suspect that repeats an EARLIER one (the same cause) is "false", with the reason
"repeat of N".
{purpose}
The person asks: {question}

=== THE CODE ===
{parts}

=== THE SUSPECTS ===
{suspects}

Judge every suspect by its number, and for a real one say in "how" what goes wrong in
the result."""

WHOLE_WORK = "Below is the WHOLE work."
PART_OF_WORK = (
    "Below is a part of the work. It has more code that you do not see: never report "
    "that something is missing when it may stand there."
)
# What of the summary such a call reads: the purpose, not the details.
PURPOSE_CHARS = 1_200


# A judge called it a bug that a class lacks what OUR summary says it has (2026-12-27).
_SUMMARY = (
    "What the work is, in the words of a model that read it. It may be wrong, and it "
    "is no promise of the work: nothing is a defect because it does not fit this text"
)


def _purpose(summary: str) -> str:
    text = " ".join(summary.split())[:PURPOSE_CHARS]
    return f"{_SUMMARY}: {text}\n" if text else ""


def build_bug_check_prompt(
    question: str,
    parts: Sequence[Part],
    reading: BugReading = BUG_READINGS[0],
    *,
    whole: bool,
    summary: str = "",
) -> str:
    if not parts:
        raise ValueError("a bug check needs at least one piece")
    return _BUG_CHECK.format(
        reviewer=reading.reviewer,
        job=reading.job,
        question=question.strip(),
        purpose=_purpose(summary),
        shown=WHOLE_WORK if whole else PART_OF_WORK,
        parts=parts_text(parts, "B"),
    )


def build_judge_bugs_prompt(
    question: str, parts: Sequence[Part], suspects: Sequence[str], *, summary: str = ""
) -> str:
    if not suspects:
        raise ValueError("the judge needs at least one suspect")
    return JUDGE_BUGS.format(
        question=question.strip(),
        purpose=_purpose(summary),
        parts=parts_text(parts, "B"),
        suspects="\n".join(f"{n}. {line}" for n, line in enumerate(suspects, start=1)),
    )


# ---- the small question of a decision model, asked before the judges (M107)
SCREEN_VERSION = 1
DOES_IT = "Does the code really do what suspect {n} says?"
DOES_IT_YES = "The lines of the code show exactly this behaviour."
DOES_IT_NO = "The suspect misreads the code, or another line handles the case."


def screen_text(question: str, parts: Sequence[Part], suspects: Sequence[str]) -> str:
    listed = "\n".join(f"{n}. {line}" for n, line in enumerate(suspects))
    return (
        f"The question of the person: {question.strip()}\n\n"
        f"=== THE CODE ===\n{parts_text(parts, 'B')}\n\n"
        f"=== THE SUSPECTS ===\n{listed}"
    )
