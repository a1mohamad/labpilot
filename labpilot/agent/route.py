"""Which node runs next: the choices on the edges of the graph (D170, D171).

Each one reads the state and gives a node name. `build_graph` draws the edges, and
nothing here calls a model.
"""

from labpilot.agent.correspondence import HALT_VERDICT
from labpilot.agent.need import DIFFER
from labpilot.agent.state import State

RESPOND = "respond"


def after_clear(state: State) -> str:
    return "ask_user" if state.get("ask") else "decide"


def after_decide(state: State) -> str:
    """No file needed, or the notes are enough: the answer at once. The gate is only for
    a question about both works (D107)."""
    need = state["need"]
    if not need.files or need.saved:
        return RESPOND
    return "gate" if len(need.sides) == 2 else "start"


def after_gate(state: State) -> str:
    found = state.get("correspondence")
    halted = found is not None and found.verdict == HALT_VERDICT
    return "halt" if halted else "start"


def after_start(state: State) -> str:
    """Everything asked for: the full check. Nothing to choose in a small work or in a
    copy: the first check at once. Already checked by code: the answer."""
    need = state["need"]
    if state["notes"].checked and need.wants == DIFFER:
        return RESPOND
    if need.everything:
        return "full_check"
    return "first_check" if state["fits"] or state["copied"] else "choose"


def after_first_check(state: State) -> str:
    """A small work that is read whole for a fact or an explanation needs no turn: the
    answer reads all of it. Nor does a check that left nothing open (`stopped`). `fast`:
    the person wants the answer after this round."""
    enough = state["read_all"] or state["notes"].stopped or state.get("fast")
    return RESPOND if enough else "think"


def after_think(state: State) -> str:
    return "act" if state["actions"] else RESPOND
