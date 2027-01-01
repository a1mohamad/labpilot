"""The words of the SECOND READER: is it true what the workers found?"""

from __future__ import annotations

from collections.abc import Sequence

from labpilot.prompts.parts import Part, parts_text
from labpilot.prompts.situation import situation_of

# The wording below is FIXED. Change it only together with this number.
SECOND_READER_VERSION = 1
CHECK_MAX_TOKENS = 8_000

SECOND_READER = """\
You are the second reader in an investigation. {situation}
The person asks: {question}

Other readers followed the code and wrote down what they found. You did not do this
work. Read the code yourself and check each finding.

=== THE CODE ===
{parts}

=== THE FINDINGS ===
{findings}

FOR EACH FINDING, in this order:
1. "example": take one tiny input, with real numbers when something is calculated, and
   follow it through the code to the last value that matters: what comes out, and what
   should come out (for a difference: what comes out in A and in B)?
2. "reason": try to disprove the finding. Does another line handle the case? Does the
   caller pass something else? Is the value set again later?
3. "verdict":
   - "real": the code does what the finding says, and it moves the result in the way
     that the finding says, in normal use, for the question of the person;
   - "small": the code does it, but only in a case that normal use never reaches, or no
     result that matters moves;
   - "wrong": a line of the code shows that it is not so. Copy that line letter by
     letter into "line". Without such a line it is not "wrong";
   - "not proven": everything else. The code below is not enough to decide, the effect
     is not clear, or it depends on a library that is not shown.
   That a thing is usual, or done on purpose, does not make a finding wrong: what counts
   is what it does to the result that the person asks about.

Call check_findings once, with one verdict for each finding by its number."""


def build_check_prompt(
    question: str,
    findings: Sequence[str],
    *,
    a: Sequence[Part],
    b: Sequence[Part],
    sides: Sequence[str],
) -> str:
    if not findings:
        raise ValueError("the second reader needs at least one finding")
    shown = [
        parts_text(parts, letter) for letter, parts in (("A", a), ("B", b)) if parts
    ]
    return SECOND_READER.format(
        situation=situation_of(sides),
        question=question.strip(),
        parts="\n\n".join(shown),
        findings="\n".join(f"{n}. {line}" for n, line in enumerate(findings, 1)),
    )
