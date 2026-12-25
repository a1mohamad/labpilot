"""The CLEAR question: the words of the rewrite C12 (D168; the study is page 38).

The node reads everything to understand the question, fills small slots, and writes ONE
short plain question. Rich input, simple output: every detail that it adds itself
(a file name, a value, a list of things to check) misled the steps after it.

The wording is the measured one, letter by letter; only the last line changed, because
the answer comes as a tool call now.
"""

from __future__ import annotations

from collections.abc import Sequence

from labpilot._text import truncate
from labpilot.prompts.followups import KEPT_ANSWER_CHARS, last_answer_excerpt
from labpilot.prompts.pieces import WORK_GUIDE

# The wording below is FIXED. Change it only together with this number.
REWRITE_VERSION = 12

REWRITE_MAX_TOKENS = 3_000
# What the pieces of the work may cost. The study sent them whole (up to 47,000 tokens
# on a big pair); the question needs the work's general words, which stand in the
# summaries and at the start of the file maps. A first guess.
REWRITE_PIECES_TOKENS = 16_000
EARLIER_QUESTIONS = 4
QUESTION_CHARS = 300

_SITUATION = {
    "AB": "Two works are uploaded: A, the REFERENCE (code, a paper or a standard the "
    'user trusts), and B, the USER\'S OWN WORK. A question about "mine", "my code" '
    'or "my results" is about B, compared with A.',
    "B": "ONE work is uploaded: B, the USER'S OWN WORK. There is no reference: never "
    "mention one.",
    "A": "ONE work is uploaded: A, a REFERENCE work (code, a paper or a standard). "
    "There is no work of the user: never mention one.",
}

REWRITE = """\
You make a user's question CLEAR for the tools that will search the uploaded work and
answer it. You do not answer it and you do not choose where to look: the tools do that,
and they work best with a SHORT, PLAIN question, like one a person who knows the work
would type. Extra details (lists of things to check, setting names, values, file names,
guesses about the cause) mislead them.

SITUATION
{situation}

{guide}

=== WORK ===
{work}

=== CHAT SO FAR ===
{history}

=== THE USER'S QUESTION ===
{question}

STEP 1. Read the work and the chat to UNDERSTAND the question. Fill these slots:
- "wish": what the user wants, in a few words: why the results differ / is it correct /
  how it works / where it is / which settings / what to change / other.
- "subject": what it is about, in the WORK'S OWN GENERAL WORDS, at the level of a
  summary heading: the work itself ("the TOML library"), a main part ("the PPO
  algorithm", "the response cache", "the validation step"), or the thing the user named.
  If the user named a part in other words, use the work's word for it. If the user named
  nothing and the wish covers the whole work, the subject is the whole work; if the work
  has a few main parts of the same kind (for example several algorithms) name them in a
  short list of names. Never a file, a class, a function, a setting name or a value,
  unless the user named it.
- "facts": what the user told (numbers, symptoms, errors, which side is theirs), in
  their meaning; "" if none.
- "missing": which of wish / subject / references ("it", "that", "the second one", "and
  X?", "what else") the user's words leave unclear; [] if none.

STEP 2. Write "clear_question" FROM THE SLOTS:
- If "missing" is [] (the question already says its wish and subject), return the user's
  question UNCHANGED, only with its English corrected (and the bracket name of the rule
  below, when it applies).
- Otherwise ONE or TWO plain sentences, at most 30 words: the subject, the user's facts,
  the wish. Like these shapes: "My <subject> (B) <the user's fact> than the reference
  <subject> (A). Why?" / "Is there a bug in my <subject>? <the user's fact>." / "How
  does <subject> work?" / "Where is <subject> handled in A and B?".
- Keep the user's wish and breadth: a broad question stays broad (never narrow it to one
  part, never add a list of things to check); a narrow one stays narrow.
- Add NO facts, causes, settings, values or names that the user did not give, except the
  subject's general name.
- Resolve references from the chat. "What else" / "more differences" keeps the earlier
  subject.
- A wrong or doubtful idea of the user is added as a check, and the user's WISH stays:
  "Is the bug in my model's replay buffer?" -> "Is there a bug in my model (B)? Does it
  really use a replay buffer?".
- When the user names a thing in their OWN words and the work has its own common name
  for it, keep the user's words and add the work's name in brackets: "the copy of the
  network (the target network)". A question that is clear except for this gets only the
  bracket. Only a name of one to four words, never a detail or a value.
- When the subject exists in the work in SEVERAL VERSIONS (for example one script per
  variant) and the user does not say which, name all of them by their short names: "my
  PPO (all its versions: plain, Atari, continuous action)". A question that is clear
  except for this gets only the bracket.
- Never more than 5 names in a list. When there are more, write one group word instead
  ("all my algorithms", "all its versions").
- SHORT limits only what YOU add. Never remove anything the user wrote: a file, a
  setting, a value, a list of things to check, which side (A or B). Keep it even when
  the question gets longer than 30 words.
- A question that already names its subject and its sides (B, A, mine, the reference,
  the paper, the standard) is CLEAR: return it unchanged (the side rule below is only
  for questions you rewrite).
- A word that fits SEVERAL main parts of the work (several algorithms each have an
  "update", several modules each have a "check") means all of them, unless the user or
  the chat says which: "the update in all my algorithms".
- With two works, a question that names no side is about BOTH works: keep both in the
  question ("in my code (B) and in the reference (A)"). A comparison ("mine vs the
  reference", "why do they differ") is about both. Only a question that asks about ONE
  side alone ("How does my code build X?", "What does the paper say about Y?") stays on
  that side.
- "ask" is only an optional OFFER and never replaces the clear question: ALWAYS write
  your best "clear_question" (a broad question about a work is about the whole work).
  Write in "ask" ONE short question to the user with 2 to 4 options only when even the
  chat and the work cannot tell what the user means; otherwise "ask" is "".

EXAMPLES (other works, only to show the shape)
- two works, a web crawler: "my crawler misses stuff" -> {{"wish": "why differ",
  "subject": "the crawler", "facts": "B misses pages A finds", "missing": ["subject"],
  "clear_question": "My crawler (B) misses pages that the reference crawler (A) finds.
  Why?"}}
- one work, a payment service: "bugs??" -> {{"wish": "is it correct", "subject": "the
  payment service", "facts": "", "missing": ["subject"], "clear_question": "Are there
  bugs in the payment service?"}}
- two works, after "Why is my crawler slower than the reference?": "and the timeout?" ->
  {{"wish": "why differ", "subject": "the timeout setting", "facts": "B is slower",
  "missing": ["references"], "clear_question": "Does the timeout setting of my crawler
  (B) differ from the reference crawler (A), and can it make mine slower?"}}

Call write_question once."""


def _chat(history: Sequence[str], last_answer: str) -> str:
    if not history:
        return "(none: this is the first question of the chat)"
    earlier = [
        f"--- earlier question {number} ---\n{truncate(text, QUESTION_CHARS)}"
        for number, text in enumerate(history[-EARLIER_QUESTIONS:], start=1)
    ]
    answer = last_answer_excerpt(last_answer, KEPT_ANSWER_CHARS)
    if answer:
        earlier.append(f"--- the answer the last one got ---\n{answer}")
    return "\n\n".join(earlier)


def build_rewrite_prompt(
    question: str,
    pieces: str,
    *,
    sides: Sequence[str],
    history: Sequence[str] = (),
    last_answer: str = "",
) -> str:
    if not question.strip():
        raise ValueError("a rewrite needs a question")
    return REWRITE.format(
        situation=_SITUATION["".join(sorted(sides))],
        guide=WORK_GUIDE,
        work=pieces,
        history=_chat(history, last_answer),
        question=question.strip(),
    )
