"""The words of the INVESTIGATOR (docs page 45): what explains the question,
what is still missing, and the next jobs. It reads the notebook and no code.

The form of a job is the one of test C3 (2026-12-31): it follows one thing through the
work. A question as a job is closed by any answer (17 of 44 facts against 35).
"""

from __future__ import annotations

from collections.abc import Sequence

from labpilot.prompts.situation import situation_of

# The wording below is FIXED. Change it only together with this number.
PLAN_VERSION = 1
PLAN_MAX_TOKENS = 6_000

PLAN = """\
You lead an investigation. {situation}
The person asks: {question}
What they want: {wants}

You do not read code yourself. Readers do it for you: each one gets ONE job and the code
for it. What they bring back stands in your notebook. This is round {turn} of at most
{turns}.

=== THE WORKS ===
{start}

=== YOUR NOTEBOOK ===
{notes}

=== CHOSEN CODE THAT NOBODY HAS READ YET ===
{unread}

DO THIS, in this order:

1. "explains": which findings answer the person, and how? One entry for each cause or
   answer: the numbers of its findings, and the chain in one or two sentences: this line
   does this, so this happens, so the person sees that. Check the direction: does it
   push the result the way that the person describes? A finding that is true but can not
   lead there does not belong here. No finding fits: an empty list.

2. "missing": what did the person ask that no finding and no checked step answers yet?
   Read their own words again, part by part. One sentence, or "" when nothing is
   missing.

3. "not_here": is the question about a file or a part that these works do not have (a
   script, a log, a config that the person names)? Then write its name, else "". When
   the question can not be answered without it, plan no jobs for other things: other
   mistakes that you could find are not what the person asked.

{jobs}
Call plan_next once."""

_JOBS = """\
4. "jobs": the next jobs, at most {most}. A GOOD JOB follows ONE thing through the work,
   from where it starts to where its result is used: something that goes in, a value
   that is calculated, something that is kept between two steps, a setting, the number
   that is reported. Then it says what usually goes wrong on this way in a work of THIS
   kind: what an expert of this field knows and no error message shows.
   - It is an order to look. It is never a question with yes or no, and it never says
     that something is right or wrong.
   - Example, for a shop program: "Follow one order from the basket to the bill. Watch
     the moment when the price is read, the order of discount and tax, what happens to
     an article that is returned, and which orders the monthly total counts."
   - "begin": the places where the reader starts, "path::Name", copied from above.
   - First a job for what is "missing". Then a job that follows a finding further: who
     uses this value, what else depends on it, what sets it? Then the parts of the work
     that no job has followed yet, the ones first that can lead to what the person sees.
   - Never a job that stands in the notebook already, in other words or not.
{empty}{direction}"""

_MAY_BE_EMPTY = """\
   - No job is left that could change the answer: an empty list. A work without a
     problem is a good end.
"""
_MUST = """\
   - At least two jobs, also when a finding seems to answer the question already. The
     first look only saw what stands out. Nobody has followed this work step by step
     yet, so nobody knows if the finding is the cause, if it is the only one, and if the
     rest is right.
"""

_DIRECTION = """\
   - The last round brought nothing new. So do not look closer at the same code: take
     another part of the work, or the way back from the result to its inputs.
"""

_LAST = """\
This is the last round, so there are no more jobs. Be exact in "missing": it tells the
person what is not answered.
"""


def build_plan_prompt(
    question: str,
    wants: str,
    *,
    sides: Sequence[str],
    start: str,
    notes: str,
    unread: Sequence[str],
    turn: int,
    turns: int,
    most: int,
    quiet: bool = False,
    must: bool = False,
) -> str:
    """`most`: how many jobs there is room for; 0 in the last round. `must`: an empty
    list will be refused."""
    jobs = _LAST
    if most:
        jobs = _JOBS.format(
            most=most,
            empty=_MUST if must else _MAY_BE_EMPTY,
            direction=_DIRECTION if quiet else "",
        )
    return PLAN.format(
        situation=situation_of(sides),
        question=question.strip(),
        wants=wants,
        turn=min(turn, turns),
        turns=turns,
        start=start.strip() or "(nothing)",
        notes=notes.strip() or "(empty)",
        unread="\n".join(f"- {name}" for name in unread) or "(nothing: all was read)",
        jobs=jobs,
    )
