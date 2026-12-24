from collections.abc import Callable
from typing import Any

from labpilot.agent.state import State

# (the state) -> the result of the model that wrote the answer.
Answer = Callable[[State], Any]


def make_respond_node(answer: Answer) -> Callable[[State], dict[str, Any]]:
    """Step 6: the answer, from the notes and the real code (D180)."""

    def respond_node(state: State) -> dict[str, Any]:
        return {"result": answer(state)}

    return respond_node
