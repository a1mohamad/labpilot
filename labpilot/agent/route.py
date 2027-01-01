"""Which node runs next: the choices on the edges of the graph (D170, D171).

Each one reads the state and gives a node name. `build_graph` draws the edges, and
nothing here calls a model.
"""

from labpilot.agent.correspondence import HALT_VERDICT
from labpilot.agent.mode import mode_named
from labpilot.agent.need import DIFFER
from labpilot.agent.prove import to_prove
from labpilot.agent.state import State
from labpilot.agent.stop_rules import no_time_for_a_reading, seconds_for_the_loop
from labpilot.clock import seconds_for_checks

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
    """Quick has no loop. And a work that the answer reads whole for a fact or an
    explanation needs none: there is nothing to follow and nothing to open."""
    if state["read_all"] or not mode_named(state.get("mode")).rounds:
        return "prove" if to_prove(state["notes"]) else RESPOND
    return "think"


def after_think(state: State) -> str:
    """Jobs to work on, or the end of the loop with its reason (`stopped`)."""
    notes = state["notes"]
    if notes.open_jobs or notes.running_job is not None:
        return "act"
    return "prove" if to_prove(notes) else RESPOND


def after_act(state: State) -> str:
    """A job whose reader asked for code goes on at once, with this code. Else the
    investigator reads what came back."""
    late = no_time_for_a_reading(seconds_for_the_loop(seconds_for_checks()))
    return "act" if state["notes"].open_jobs and not late else "think"
