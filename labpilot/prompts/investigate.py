"""The words of the agent (D170, D172): its first turn, and every turn after it.

The first turn does the job of the old router and planner: from the file maps it
chooses the places to look at and writes what to search. The later turns read what was
found, keep or drop guesses, and choose the next actions, or stop.
Rules kept from the measured prompts: follow the parent class, up to three parts for a
vague question, look at settings AND behaviour, a hint is a guess and never a cause.
"""

from __future__ import annotations

from collections.abc import Sequence

from labpilot.prompts.parts import Part, parts_text
from labpilot.prompts.pieces import WORK_GUIDE

# The wording below is FIXED. Change it only together with these numbers.
CHOOSE_VERSION = 1
TURN_VERSION = 1

CHOOSE_MAX_TOKENS = 5_000
TURN_MAX_TOKENS = 6_000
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

TURN = """\
You are the investigator of LabPilot. {situation}
The person asks: {question}
What they want: {wants}

You work in turns. Each turn you read what is known, settle your guesses, and choose the
next actions, or stop. This is turn {turn} of at most {turns}.

=== WHAT CODE KNOWS ===
{start}

=== YOUR NOTES ===
{notes}

=== THE OPEN CODE ===
{parts}

HOW TO WORK
1. Read the findings and the open code. For each guess decide: "supported" (the findings
   or the code prove it: name the finding numbers), "rejected" (the code shows it is not
   so), or "open". Add a new guess only when the code gives you a reason for it.
2. For a question about a cause, ask of each guess: does it really lead to what the
   person sees? Say the chain: this line, so this happens, so the result moves. A
   difference that cannot produce it is not a cause.
3. Did you see something in the open code that matters and is not in the findings? Write
   it in
   "seen", with one line copied letter by letter. Only real things; nothing is fine.
4. Choose at most {actions} actions that could CHANGE your answer: settle an open guess,
   or check the strongest cause you have not looked at. Never repeat something under
   ALREADY DONE.
5. Stop ("done": true) when nothing open could change the answer. "Nothing important
   found" is a good end. Do not go on only to look busy, and do not make up a guess to
   have one.

THE ACTIONS
{tools}
Places are written "path::Name", with the names you see above.

Call take_turn once."""

TOOL_WORDS: dict[str, str] = {
    "read": "open a function, a class, a section or a small file. Give places in a "
    "and b.",
    "text_search": "every place with an exact text or name on a whole side. Only this "
    'can show that a side does NOT have something. Give "text"; name a side with any '
    "of its places in a or b, or leave both empty for both sides.",
    "follow_links": "open what a place uses, its parent class and who calls it. Give "
    "one place in a or b.",
    "search": 'find code by meaning. Give "text" (words that stand in the code), and '
    "files in a or b to look inside them.",
    "compare": "two careful readers list the real differences between places of A and "
    "places of B. Give both a and b.",
    "bug_check": "an expert reads places of B alone and a judge checks what is found. "
    "Give b.",
    "analyze_results": "read the numbers that the works report (tables, logs, outputs) "
    "and what they mean. Give nothing.",
}

_SITUATION = {
    "AB": "It compares two works: A is the reference, B is the person's own work.",
    "A": "It reads one work: A, a reference that the person trusts. Explain it; never "
    "look for mistakes in it.",
    "B": "It reads one work: B, the person's own work. There is no reference.",
}


def build_choose_prompt(
    question: str, wants: str, pieces: str, *, sides: Sequence[str]
) -> str:
    key = "".join(sorted(sides))
    return CHOOSE.format(
        situation=_SITUATION[key],
        question=question.strip(),
        wants=wants,
        guide=WORK_GUIDE,
        pieces=pieces,
        pairing=_PAIRING if key == "AB" else "",
        places=PLACES_A_SIDE,
    )


def build_turn_prompt(
    question: str,
    wants: str,
    *,
    sides: Sequence[str],
    start: str,
    notes: str,
    a: Sequence[Part],
    b: Sequence[Part],
    tools: Sequence[str],
    turn: int,
    turns: int,
    actions: int,
) -> str:
    shown = [
        parts_text(parts, letter) for letter, parts in (("A", a), ("B", b)) if parts
    ]
    return TURN.format(
        situation=_SITUATION["".join(sorted(sides))],
        question=question.strip(),
        wants=wants,
        turn=turn,
        turns=turns,
        start=start.strip() or "(nothing)",
        notes=notes.strip() or "(nothing yet)",
        parts="\n\n".join(shown) or "(no code is open)",
        actions=actions,
        tools="\n".join(f"- {name}: {TOOL_WORDS[name]}" for name in tools),
    )
