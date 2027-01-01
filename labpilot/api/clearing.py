"""Step 1, CLEAR?: is the person's question clear, and if not, write it clearly."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from functools import partial

from labpilot.agent import (
    CLEAR_TOOL_NAME,
    Clear,
    ClearError,
    ClearQuestion,
    State,
    clear_schema,
    present_sides,
    read_clear,
)
from labpilot.api.deciding import about_the_works, needs_a_file
from labpilot.api.pieces import QuestionPieces
from labpilot.api.tool_calls import ask_tool
from labpilot.llm import (
    AllFreeTiersExhausted,
    LLMClient,
    Tool,
    decide_with,
    limits,
    models_for,
    yes_no,
)
from labpilot.prompts import (
    ALONE,
    ALONE_NO,
    ALONE_YES,
    CLEAR,
    CLEAR_NO,
    CLEAR_YES,
    REWRITE_MAX_TOKENS,
    REWRITE_PIECES_TOKENS,
    REWRITE_VERSION,
    build_rewrite_prompt,
    decide_text,
    later_text,
)

logger = logging.getLogger(__name__)

CLEAR_TOOL = Tool(
    name=CLEAR_TOOL_NAME,
    description="Write the user's question so that it is clear.",
    parameters=clear_schema(),
)
IS_CLEAR = {"clear": yes_no(CLEAR, yes=CLEAR_YES, no=CLEAR_NO)}

# From this probability on, a question is taken as clear. Each number belongs to ONE
# model and ONE wording (CLEAR_VERSION). Measured on the 167 frozen questions, one run
# (M94): Decision 2 at 0.7 sends 110 of 121 vague ones to the rewrite and keeps 38 of 46
# clear ones; Decision 1 at 0.6 sends 102 of 108 and keeps 34 of 46. A vague question
# costs more than a needless rewrite, so the limit is above the middle.


# The same for "does this later question stand alone?" (M109): 112 examples in 28 chats,
# written for this. At these numbers none of the 56 that need the chat was taken as
# alone; 4 (Decision 1) and 15 (Decision 2) of the other 56 got a needless rewrite.
STANDS_ALONE = {"alone": yes_no(ALONE, yes=ALONE_YES, no=ALONE_NO)}


def stands_alone(question: str, history: Sequence[str]) -> bool:
    """False also when no decision model answers: then the rewrite reads the chat."""
    if not history:
        return True
    try:
        got = decide_with(
            models_for("alone"), later_text(question, history), STANDS_ALONE
        )
    except AllFreeTiersExhausted:
        return False
    chance = got.answers["alone"].value
    logger.info("stands alone: %.2f (%s)", chance, got.model.model)
    return chance >= limits("alone", got.model)["alone"]


def is_clear(question: str, sides: tuple[str, ...]) -> bool:
    """False also when no decision model answers: the rewrite is the safe way."""
    try:
        got = decide_with(models_for("clear"), decide_text(question, sides), IS_CLEAR)
    except AllFreeTiersExhausted:
        return False
    chance = got.answers["clear"].value
    logger.info("clear: %.2f (%s)", chance, got.model.model)
    return chance >= limits("clear", got.model)["clear"]


def _is_general(question: str, state: State, sides: tuple[str, ...]) -> bool:
    """A question of general knowledge, asked while files are open. The rewrite takes
    every question for one about the work, so it may not read this one: 26 and 30 of 32
    such questions went to it, and 5 and 3 with this check. None of 32 short questions
    about the work was held back (two works, two decision models, 2027-01-01)."""
    return not needs_a_file(decide_text(question, sides, about_the_works(state, sides)))


def make_clearer(client: LLMClient, pieces: QuestionPieces) -> Clear:
    def clear(state: State) -> ClearQuestion:
        asked = state["question"]
        sides = present_sides(state.get("a", ""), state.get("b", ""))
        history = state.get("history", [])
        # A question later in the chat may point back ("and the second one?"), and
        # only the rewrite reads the chat.
        if stands_alone(asked, history) and (
            is_clear(asked, sides) or _is_general(asked, state, sides)
        ):
            return ClearQuestion(asked)
        prompt = build_rewrite_prompt(
            asked,
            pieces.text(state, sides, budget=REWRITE_PIECES_TOKENS),
            sides=sides,
            history=history,
            last_answer=state.get("last_answer", ""),
        )
        made = ask_tool(
            client,
            prompt,
            tool=CLEAR_TOOL,
            max_tokens=REWRITE_MAX_TOKENS,
            read=partial(read_clear, asked=asked),
            errors=(ClearError,),
        )
        if made is None:
            raise ClearError("no tier could write the question")
        logger.info("rewrite v%d: %r -> %r", REWRITE_VERSION, asked, made.question)
        return made

    return clear
