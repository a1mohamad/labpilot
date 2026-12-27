from collections.abc import Callable
from typing import Any

from labpilot.agent.cases import Load, case_of
from labpilot.agent.run_actions import Tools, noted, run_actions
from labpilot.agent.state import State


def make_act_node(load: Load, tools: Tools) -> Callable[[State], dict[str, Any]]:
    """Code runs the actions that the agent chose, all at the same time."""

    def act_node(state: State) -> dict[str, Any]:
        done = run_actions(state["actions"], case_of(state, load), tools)
        opened = [place for _, look in done for place in look.places]
        notes = noted(state["notes"], done).with_asked(opened)
        return {"notes": notes, "actions": ()}

    return act_node
