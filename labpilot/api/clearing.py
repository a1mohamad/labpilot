"""Step 1, CLEAR?: is the person's question clear, and if not, write it clearly."""

from __future__ import annotations

import logging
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
    CLEAR,
    CLEAR_NO,
    CLEAR_YES,
    REWRITE_MAX_TOKENS,
    REWRITE_PIECES_TOKENS,
    REWRITE_VERSION,
    build_rewrite_prompt,
    decide_text,
)

logger = logging.getLogger(__name__)

CLEAR_TOOL = Tool(
    name=CLEAR_TOOL_NAME,
    description="Write the user's question so that it is clear.",
    parameters=clear_schema(),
)
IS_CLEAR = {"clear": yes_no(CLEAR, yes=CLEAR_YES, no=CLEAR_NO)}

# From this probability on, a question is taken as clear. It belongs to ONE model and
# ONE wording (CLEAR_VERSION), and it is high on purpose: a rewrite of a clear question
# costs some seconds, a vague question misleads every step after it.
CLEAR_FROM = {"gemini-decision-2": 0.8, "gemini-decision-1": 0.8}
CLEAR_MODELS = tuple(DecisionModel("GOOGLE", name) for name in CLEAR_FROM)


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
        if not history and is_clear(asked, sides):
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
