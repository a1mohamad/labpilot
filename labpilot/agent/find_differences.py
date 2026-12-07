from collections.abc import Callable, Sequence
from functools import partial
from typing import TypedDict

from labpilot.agent._safety_net import or_nothing
from labpilot.agent.chosen import Chosen, chosen_of
from labpilot.agent.claim import METHOD
from labpilot.agent.difference import Difference
from labpilot.agent.errors import DifferencesError
from labpilot.agent.state import State

STEP = "find_differences"

# (A, B, A's method facts, what the planner chose) -> the differences.
FindDifferences = Callable[[str, str, Sequence[str], Chosen], tuple[Difference, ...]]


class DifferencesTask(TypedDict, total=False):
    a: str
    b: str
    facts: tuple[str, ...]
    # D155: the question and the files the plan named, plain text so a
    # checkpoint can hold them.
    question: str
    named_a: tuple[str, ...]
    named_b: tuple[str, ...]


def wants_differences(state: State) -> bool:
    has_both = bool(state.get("a") and state.get("b"))
    return has_both and STEP in state["plan"].steps


def differences_task(state: State) -> DifferencesTask:
    claims = state.get("claims", ())
    facts = tuple(claim.text for claim in claims if claim.kind == METHOD)
    chosen = chosen_of(state.get("question", ""), state.get("plan"))
    return {
        "a": state["a"],
        "b": state["b"],
        "facts": facts,
        "question": chosen.question,
        "named_a": chosen.named_a,
        "named_b": chosen.named_b,
    }


def chosen_in(task: DifferencesTask) -> Chosen:
    return Chosen(
        question=task.get("question", ""),
        named_a=tuple(task.get("named_a", ())),
        named_b=tuple(task.get("named_b", ())),
    )


def make_find_differences_node(
    find: FindDifferences,
) -> Callable[[DifferencesTask], dict[str, list[Difference]]]:
    def find_differences_node(task: DifferencesTask) -> dict[str, list[Difference]]:
        run = partial(find, task["a"], task["b"], task["facts"], chosen_in(task))
        return {"differences": or_nothing(run, DifferencesError, "differences")}

    return find_differences_node
