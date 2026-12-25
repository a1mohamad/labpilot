from collections.abc import Callable
from dataclasses import replace
from typing import Any

from labpilot.agent.notes import Notes
from labpilot.agent.state import State, works_of


def make_remember_node(
    answer_text: Callable[[Any], str],
) -> Callable[[State], dict[str, Any]]:
    """Step 7: what the chat keeps (D177): the clear question, the answer, the notes.

    Not the prompt and not the open code: a chat on the search path used to save about
    150 KB a message.
    """

    def remember_node(state: State) -> dict[str, Any]:
        notes = state.get("notes") or Notes()
        return {
            "history": [state["question"]],
            "last_answer": answer_text(state["result"]),
            "notes_of": works_of(state),
            "notes": replace(notes, open=()),
            "claims": (),
            "ask": "",
            "actions": (),
        }

    return remember_node
