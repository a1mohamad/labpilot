from collections.abc import Callable
from typing import Any

from langgraph.types import interrupt

from labpilot.agent.state import State

# What the person typed is capped, because it goes into the prompts as it is.
MAX_REPLY_CHARS = 1_000

# A skip is the empty text. It is NOT None: `Command(resume=None)` crashes
# LangGraph 1.2.12 (`resume_is_map` is used before it is set), measured on
# 2026-11-12.
SKIPPED = ""


def clean_reply(reply: Any) -> str:
    """What the person answered, as a short plain text. A skip gives ""."""
    if not isinstance(reply, str):
        return SKIPPED
    return reply.strip()[:MAX_REPLY_CHARS]


def make_ask_user_node() -> Callable[[State], dict[str, Any]]:
    """Pause the graph with the offer of the rewrite, and keep the reply (D109, V33).

    LangGraph saves the graph at the pause, the run returns to the caller with the
    question, and the next call with `Command(resume=reply)` starts THIS function again
    from its first line: `interrupt` then returns the reply at once. So nothing may
    come before it that is slow or not repeatable.
    """

    def ask_user_node(state: State) -> dict[str, Any]:
        reply = clean_reply(interrupt({"question": state["ask"]}))
        return {"user_reply": reply}

    return ask_user_node
