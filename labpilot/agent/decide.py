import logging
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from labpilot.agent.errors import DecideError
from labpilot.agent.need import Need, present_sides, safe_need, settled
from labpilot.agent.state import State, works_of

logger = logging.getLogger(__name__)

Decide = Callable[[State], Need]


def make_decide_node(decide: Decide) -> Callable[[State], dict[str, Any]]:
    """Step 2: what does the clear question need? Unsure means: read more, not less."""

    def decide_node(state: State) -> dict[str, Any]:
        sides = present_sides(state.get("a", ""), state.get("b", ""))
        if not sides:
            return {"need": safe_need(sides)}
        try:
            made = decide(state)
        except DecideError as exc:
            logger.warning("nobody could decide, the safe default runs: %s", exc)
            made = safe_need(sides)
        need = settled(made, sides)
        if need.saved and state.get("notes_of") != works_of(state):
            # The person sent another file since: "is it fixed now?" may not be answered
            # from what was found in the old one.
            need = replace(need, saved=False)
        logger.info("need: %s", need)
        return {"need": need}

    return decide_node
