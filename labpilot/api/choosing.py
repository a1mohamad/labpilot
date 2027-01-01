"""The model call that chooses places when no decision model scores the functions."""

from __future__ import annotations

import logging
from functools import partial

from labpilot.agent import (
    CHOOSE_TOOL_NAME,
    Case,
    Choice,
    Choose,
    State,
    TurnError,
    choose_schema,
    read_choice,
)
from labpilot.api.pieces import QuestionPieces
from labpilot.api.tool_calls import ask_tool
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import (
    CHOOSE_MAX_TOKENS,
    CHOOSE_PIECES_TOKENS,
    WANTS,
    build_choose_prompt,
)

logger = logging.getLogger(__name__)


def make_chooser(client: LLMClient, pieces: QuestionPieces) -> Choose:
    def choose(state: State, case: Case) -> Choice:
        sides = tuple(case.works)
        prompt = build_choose_prompt(
            case.question,
            WANTS[case.wants],
            pieces.text(state, sides, budget=CHOOSE_PIECES_TOKENS),
            sides=sides,
        )
        made = ask_tool(
            client,
            prompt,
            tool=Tool(
                name=CHOOSE_TOOL_NAME,
                description="Choose where to look first.",
                parameters=choose_schema(sides),
            ),
            max_tokens=CHOOSE_MAX_TOKENS,
            read=partial(read_choice, works=case.works),
            errors=(TurnError,),
        )
        if made is None:
            raise TurnError("no tier could choose places")
        logger.info("choice: A %s, B %s, search %s", made.a, made.b, made.searches)
        return made

    return choose
