"""Step 2, DECIDE: what does the clear question need? (D171, D182)

A decision model answers in about half a second. When it is unsure, or none answers, a
normal model decides; when that fails too, the node takes the safe default.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from functools import partial

from labpilot.agent import (
    DECIDE_TOOL_NAME,
    Decide,
    DecideError,
    Need,
    Notes,
    State,
    decide_schema,
    present_sides,
    read_need,
)
from labpilot.api.finding_lines import notes_text
from labpilot.api.tool_calls import ask_tool
from labpilot.llm import (
    AllFreeTiersExhausted,
    LLMClient,
    Tool,
    choice,
    decide_with,
    limits,
    models_for,
    yes_no,
)
from labpilot.prompts import (
    ABOUT,
    DECIDE_MAX_TOKENS,
    EVERYTHING,
    EVERYTHING_NO,
    EVERYTHING_YES,
    NEEDS_FILES,
    NEEDS_FILES_NO,
    NEEDS_FILES_YES,
    SAVED,
    SAVED_NO,
    SAVED_YES,
    SIDES,
    WANT,
    WANTS,
    build_decide_prompt,
    decide_text,
    saved_text,
)

logger = logging.getLogger(__name__)

# What the limits of the job "need" mean (llm/decisions/jobs.py): below `files` the
# question needs no file; that one is low on purpose, because a file that is not read is
# a wrong answer and a file read for nothing costs seconds. A choice with less than
# `sure` is unsure. `everything` starts a long check of all files, so it must be clearly
# asked. From `saved` on, the notes of the chat are enough.
FILES = yes_no(NEEDS_FILES, yes=NEEDS_FILES_YES, no=NEEDS_FILES_NO)
_WANTS = choice(WANT, WANTS)
_EVERYTHING = yes_no(EVERYTHING, yes=EVERYTHING_YES, no=EVERYTHING_NO)
_ABOUT = choice(ABOUT, SIDES)
_SAVED = {"saved": yes_no(SAVED, yes=SAVED_YES, no=SAVED_NO)}


def needs_a_file(text: str) -> bool:
    """False only when a decision model is sure that the question needs no file. `text`
    is that of `decide_text`."""
    try:
        got = decide_with(models_for("need"), text, {"files": FILES})
    except AllFreeTiersExhausted:
        return True
    return got.answers["files"].value >= limits("need", got.model)["files"]


def about_the_works(state: State, sides: Sequence[str]) -> dict[str, str]:
    """The summary of each uploaded work."""
    return {side: state.get(f"summary_{side.lower()}", "") for side in sides}


def _by_decision_model(text: str, sides: tuple[str, ...]) -> Need | None:
    """The need, or None when the model is unsure or no model answered."""
    asked = {"files": FILES, "wants": _WANTS, "everything": _EVERYTHING}
    if len(sides) == 2:
        asked["about"] = _ABOUT
    try:
        decided = decide_with(models_for("need"), text, asked)
    except AllFreeTiersExhausted:
        return None
    got, of = decided.answers, limits("need", decided.model)
    if got["files"].value < of["files"]:
        return Need(files=False, sides=())
    wants = got["wants"]
    if wants.probabilities.get(wants.value, 0.0) < of["sure"]:
        return None
    about = sides
    side = got.get("about")
    if side is not None and side.probabilities.get(side.value, 0.0) >= of["sure"]:
        about = tuple(one for one in sides if one in side.value)
    return Need(
        files=True,
        sides=about,
        wants=wants.value,
        everything=got["everything"].value >= of["everything"],
    )


def _by_normal_model(client: LLMClient, text: str, sides: tuple[str, ...]) -> Need:
    made = ask_tool(
        client,
        build_decide_prompt(text, sides),
        tool=Tool(
            name=DECIDE_TOOL_NAME,
            description="Decide what the question needs.",
            parameters=decide_schema(sides),
        ),
        max_tokens=DECIDE_MAX_TOKENS,
        read=partial(read_need, sides=sides),
        errors=(DecideError,),
    )
    if made is None:
        raise DecideError("no tier could decide")
    return made


def _saved_is_enough(state: State) -> bool:
    """True when the notes and the last answer of this chat hold the answer."""
    notes = state.get("notes") or Notes()
    last_answer = state.get("last_answer", "")
    if not state.get("history") or not (notes.findings or last_answer):
        return False
    text = saved_text(state["question"], notes_text(notes), last_answer)
    try:
        got = decide_with(models_for("need"), text, _SAVED)
    except AllFreeTiersExhausted:
        return False
    enough = limits("need", got.model)["saved"]
    return got.answers["saved"].value >= enough


def make_decider(client: LLMClient) -> Decide:
    def decide(state: State) -> Need:
        sides = present_sides(state.get("a", ""), state.get("b", ""))
        text = decide_text(state["question"], sides, about_the_works(state, sides))
        need = _by_decision_model(text, sides) or _by_normal_model(client, text, sides)
        if need.files and not need.everything and _saved_is_enough(state):
            need = Need(True, need.sides, need.wants, saved=True)
        return need

    return decide
