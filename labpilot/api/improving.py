"""The prompt optimizer for a question without files (V55): the part behind the button.

A model corrects and orders the person's own words, and code checks the result. When
code sees that something was lost or made up, the person's own words come back: a hidden
change of the meaning is worse than a typo.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass

from labpilot.api.kept_facts import what_changed, with_code, without_code
from labpilot.api.tool_calls import ask_tool
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import OPTIMIZE_MAX_TOKENS, build_optimize_prompt

logger = logging.getLogger(__name__)

MAX_ASK_CHARS = 300
_TEXT = {"type": "string"}
IMPROVE_TOOL = Tool(
    name="improve_question",
    description="Give the user's question back, with the smallest changes.",
    parameters={
        "type": "object",
        "properties": {
            "already_good": {"type": "boolean"},
            "question": _TEXT,
            "ask": _TEXT,
        },
        "required": ["already_good", "question"],
    },
)


@dataclass(frozen=True, slots=True)
class Improved:
    """`ask`: one short question to the person, when nobody can know the wish. `why`:
    why the new text was thrown away, "" when it was kept."""

    question: str
    changed: bool = False
    ask: str = ""
    why: str = ""


class _NoQuestion(ValueError):
    pass


def improve_question(
    client: LLMClient, asked: str, history: Sequence[str] = (), last_answer: str = ""
) -> Improved:
    asked = asked.strip()
    draft, pieces = without_code(asked)

    def read(arguments: dict[str, object]) -> tuple[str, str]:
        text, ask = arguments.get("question"), arguments.get("ask")
        if not isinstance(text, str) or not text.strip():
            raise _NoQuestion("there is no 'question'")
        offer = " ".join(ask.split())[:MAX_ASK_CHARS] if isinstance(ask, str) else ""
        return draft if arguments.get("already_good") is True else text.strip(), offer

    made = ask_tool(
        client,
        build_optimize_prompt(draft, history, last_answer),
        tool=IMPROVE_TOOL,
        max_tokens=OPTIMIZE_MAX_TOKENS,
        read=read,
        errors=(_NoQuestion,),
    )
    if made is None:
        return Improved(asked, why="no model answered")
    text, ask = made
    chat = "\n".join([*history, last_answer])
    if why := what_changed(draft, text, chat):
        logger.info("the better question was thrown away: %s", why)
        return Improved(asked, ask=ask, why=why)
    return Improved(with_code(text, pieces), changed=text != draft, ask=ask)
