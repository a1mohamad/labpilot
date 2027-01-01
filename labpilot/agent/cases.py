from collections.abc import Callable

from labpilot.agent.state import State
from labpilot.agent.tools import Case
from labpilot.agent.work import Works

# (id of A, id of B) -> the loaded works. It loads a side once for a question (D174).
Load = Callable[[str, str], Works]


def case_of(state: State, load: Load) -> Case:
    """What the tools work for: the clear question and only the sides it is about."""
    need = state["need"]
    works = load(state.get("a", ""), state.get("b", ""))
    question = state["question"]
    if reply := state.get("user_reply", ""):
        question = f"{question}\n(The person was asked and said: {reply})"
    return Case(
        question=question,
        works={side: work for side, work in works.items() if side in need.sides},
        wants=need.wants,
        summaries={side: state.get(f"summary_{side.lower()}", "") for side in works},
        asked=state.get("asked", ""),
    )
