import logging
from collections.abc import Callable
from typing import Any

from labpilot.agent.clear_schema import ClearQuestion
from labpilot.agent.errors import ClearError
from labpilot.agent.state import State

logger = logging.getLogger(__name__)

# (the state) -> the clear question. It raises ClearError when no model could do it.
Clear = Callable[[State], ClearQuestion]


def make_clear_node(clear: Clear) -> Callable[[State], dict[str, Any]]:
    """Step 1: the person's words become a question the tools can work with.

    `asked` keeps the person's own words. Without a file there is nothing to look up:
    the chat answer reads the earlier questions itself. A rewrite only helps, so when
    it fails the question goes on as it was written.
    """

    def clear_node(state: State) -> dict[str, Any]:
        asked = state["question"]
        same = {"asked": asked, "question": asked, "ask": "", "user_reply": ""}
        if not (state.get("a") or state.get("b")):
            return same
        try:
            made = clear(state)
        except ClearError as exc:
            logger.warning("the question goes on as it was written: %s", exc)
            return same
        return {**same, "question": made.question, "ask": made.ask}

    return clear_node
