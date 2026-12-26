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
from labpilot.api.pieces import QuestionPieces
from labpilot.api.tool_calls import ask_tool
from labpilot.llm import (
    AllFreeTiersExhausted,
    DecisionModel,
    LLMClient,
    Tool,
    decide_with,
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
CLEAR_FROM = {"gemini-decision-2": 0.7, "gemini-decision-1": 0.6}
CLEAR_MODELS = tuple(DecisionModel("GOOGLE", name) for name in CLEAR_FROM)


# The same for "does this later question stand alone?" (M109): 112 examples in 28 chats,
# written for this. At these numbers none of the 56 that need the chat was taken as
# alone; 4 (Decision 1) and 15 (Decision 2) of the other 56 got a needless rewrite.
STANDS_ALONE = {"alone": yes_no(ALONE, yes=ALONE_YES, no=ALONE_NO)}
ALONE_FROM = {"gemini-decision-1": 0.25, "gemini-decision-2": 0.3}
ALONE_MODELS = tuple(DecisionModel("GOOGLE", name) for name in ALONE_FROM)


def stands_alone(question: str, history: Sequence[str]) -> bool:
    """False also when no decision model answers: then the rewrite reads the chat."""
    if not history:
        return True
    try:
        got = decide_with(ALONE_MODELS, later_text(question, history), STANDS_ALONE)
    except AllFreeTiersExhausted:
        return False
    chance = got.answers["alone"].value
    logger.info("stands alone: %.2f (%s)", chance, got.model.model)
    return chance >= ALONE_FROM[got.model.model]


def is_clear(question: str, sides: tuple[str, ...]) -> bool:
    """False also when no decision model answers: the rewrite is the safe way."""
    try:
        got = decide_with(CLEAR_MODELS, decide_text(question, sides), IS_CLEAR)
    except AllFreeTiersExhausted:
        return False
    chance = got.answers["clear"].value
    logger.info("clear: %.2f (%s)", chance, got.model.model)
    return chance >= CLEAR_FROM[got.model.model]


def make_clearer(client: LLMClient, pieces: QuestionPieces) -> Clear:
    def clear(state: State) -> ClearQuestion:
        asked = state["question"]
        sides = present_sides(state.get("a", ""), state.get("b", ""))
        history = state.get("history", [])
        # A question later in the chat may point back ("and the second one?"), and
        # only the rewrite reads the chat.
        if stands_alone(asked, history) and is_clear(asked, sides):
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
