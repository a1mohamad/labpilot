"""The words of a READER with one job (docs page 45).

The open question of the wide reading stands in it, because it finds most in one call
(tests A and C1 to C3). The job only says where to begin. "fine" needs its own line, and
"need" is how a reader opens code: the tools bring it, and the same job goes on.
"""

from __future__ import annotations

from collections.abc import Sequence

from labpilot.prompts.parts import Part, parts_text
from labpilot.prompts.situation import situation_of

# The wording below is FIXED. Change it only together with this number.
JOB_VERSION = 1
JOB_MAX_TOKENS = 12_000

JOB = """\
You are an expert reader in an investigation. {situation}
The person asks: {question}

YOUR JOB: {title}
{job}
{told}
HOW TO WORK
Go along this way step by step. At each step say to yourself what comes in, what the
line REALLY does with it (not what its name or its comment says), and what comes out.
Then ask what should happen there{should}. Try a small example with real values when the
code calculates, chooses or counts something. Follow a name back to the line that sets
its value.

{report}
"need": code that decides something in your job and that is NOT below. Do not guess what
it does: ask for it, and you get it for your next turn. At most four.
- read: a function, a class or a file by its name ("path::Name").
- follow_links: what a part uses, its parent class, and who calls it.
- text_search: every place with an exact text on a whole side. Only this can show that a
  side never does something.
- search: code by its meaning, when you do not know a name.
When everything that you need is below, "need" is empty.

=== KNOWN ALREADY (do not report it again; you may correct it) ===
{known}
{rejected}
=== THE CODE{whole} ===
{parts}

Call report once."""

_FINDS = """\
"findings": every step where what really happens is not what should happen. And
everything else in the code below, also outside of your job, that answers the question
of the person: {looks_for}. For each one FIRST copy the line that shows it, letter by
letter{lines}. Then say what is wrong or different there, and then what it changes in
the result that the person sees.
- Leave out style, names, comments, logging, missing tests and speed, and another way to
  write the same calculation.
- What matters most comes first, at most eight. When there is nothing, the list is
  empty: that is a complete and good answer, and an invented finding harms the person.
"fine": up to six steps of your way that you followed and that are right, each with its
line. Only steps that could have been wrong and would then matter for the question."""

_EXPLAINS = """\
"fine": the steps of the way that answer the question, in the order in which they
happen, each with its line copied letter by letter and one sentence that says what it
does. At most eight. Do not look for mistakes."""

_SHOULD = {
    "AB": ": what does A do at this step, and what does the method need",
    "B": ": what does the method need by its known definition, and what does the next "
    "step expect",
    "A": "",
}
_LOOKS_FOR = {
    "AB": "what is different between the two works, or wrong in B on its own, and "
    "changes the result",
    "B": "what is wrong in the work and changes the result",
}
_LINES = {
    "AB": ", one of A and one of B. When one side never does it, leave its line out "
    'and say so in "missing_in", with the exact name to search in "look_for". For a '
    "mistake of B on its own only the line of B",
    "B": "",
}


def build_job_prompt(
    question: str,
    title: str,
    job: str,
    *,
    sides: Sequence[str],
    a: Sequence[Part],
    b: Sequence[Part],
    whole: bool,
    finds: bool,
    known: Sequence[str] = (),
    rejected: Sequence[str] = (),
    told: Sequence[str] = (),
) -> str:
    """`finds`: look for differences and mistakes, or only explain. `told`: what the
    tools said about the code that this reader asked for in its last turn. `rejected`:
    suspects that the judges threw out."""
    key = "".join(sorted(sides))
    shown = [
        parts_text(parts, letter) for letter, parts in (("A", a), ("B", b)) if parts
    ]
    if not shown:
        raise ValueError("a reader needs at least one piece of code")
    report = _EXPLAINS
    if finds:
        report = _FINDS.format(looks_for=_LOOKS_FOR[key], lines=_LINES[key])
    asked = ""
    if told:
        lines = "\n".join(f"- {line}" for line in told)
        asked = f"\nYOU ASKED FOR MORE CODE. It is below now. The tools say:\n{lines}\n"
    thrown_out = ""
    if rejected:
        lines = "\n".join(f"- {line}" for line in rejected)
        thrown_out = f"\n=== JUDGED ALREADY, AND NO PROBLEM ===\n{lines}\n"
    return JOB.format(
        situation=situation_of(sides),
        question=question.strip(),
        title=title,
        job=job,
        told=asked,
        should=_SHOULD[key] if finds else "",
        report=report,
        known="\n".join(f"- {line}" for line in known) or "(nothing yet)",
        rejected=thrown_out,
        whole=" (all of it)" if whole else " (a part of the work; there is more)",
        parts="\n\n".join(shown),
    )
