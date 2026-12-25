from collections.abc import Callable
from typing import Any

from labpilot.agent.state import State


def make_halt_node(
    halt_answer: Callable[[str, str, str], Any],
) -> Callable[[State], dict[str, Any]]:
    """The gate said NONE: a prepared answer from the two summaries, no model."""

    def halt_node(state: State) -> dict[str, Any]:
        reason = state["correspondence"].reason
        found = halt_answer(state["summary_a"], state["summary_b"], reason)
        return {"result": found}

    return halt_node
