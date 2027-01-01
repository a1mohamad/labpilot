"""The words of the CHOICE of places (D172): the second road, for the minute in which no
decision model scores the functions of a big work.

Rules kept from the measured prompts: follow the parent class, up to three parts for a
vague question, look at settings AND behaviour, a hint is a guess and never a cause.
"""

from __future__ import annotations

from collections.abc import Sequence

from labpilot.prompts.pieces import WORK_GUIDE
from labpilot.prompts.situation import situation_of

# The wording below is FIXED. Change it only together with these numbers.
CHOOSE_VERSION = 1

CHOOSE_MAX_TOKENS = 5_000
# What the pieces of the works may cost in the first turn: the old planner had 24,000.
CHOOSE_PIECES_TOKENS = 22_000

CHOOSE = """\
You are the investigator of LabPilot. {situation}
The person asks: {question}
What they want: {wants}

You see no code yet, only a map of the work. Choose where to look first.

{guide}

=== WORK ===
{pieces}

HOW TO CHOOSE
1. Find the subject of the question. If it names a part (an algorithm, a model, a
   function, a section, a setting), stay with that part. If it does not and the work
   holds several parts of the same kind, take up to three of them, the ones both sides
   have and that fit the words best.
2. Name the places that hold it: "path::Name" for a function, a class or a section
   ("path" alone for a whole small file). Copy paths and names exactly from the FILE
   MAP. Take the places that DO the work: where the values are set (the constructor, a
   config, the arguments) and where the main steps run (the loop, the update, the loss,
   the check, the evaluation). {pairing}
3. Follow the parents: when a class inherits from a class of the same work, the defaults
   or the main loop may live in the parent. Add that place too.
4. Write 1 to 4 guesses: possible answers to the question, short, each one a thing that
   the code can prove or disprove. Look for causes in settings AND in behaviour. The
   matched settings and the one-side names are hints, not causes.
5. Write 1 to 4 searches for what you cannot name: words that stand in the code or the
   text itself, never a question.

At most {places} places a side, the most important first. Call choose_places once."""

_PAIRING = "Name the matching places of BOTH sides, so that they can be compared."
PLACES_A_SIDE = 6


def build_choose_prompt(
    question: str, wants: str, pieces: str, *, sides: Sequence[str]
) -> str:
    key = "".join(sorted(sides))
    return CHOOSE.format(
        situation=situation_of(sides),
        question=question.strip(),
        wants=wants,
        guide=WORK_GUIDE,
        pieces=pieces,
        pairing=_PAIRING if key == "AB" else "",
        places=PLACES_A_SIDE,
    )
