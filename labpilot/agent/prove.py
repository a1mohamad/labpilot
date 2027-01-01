"""PROVE: the main findings are read once more, with a fresh prompt, at the end of the
loop. A strong judge after every round was silent in 39 of 92 calls, and each one cost
the loop a minute (2026-12-31)."""

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any

from labpilot.agent.cases import Load, case_of
from labpilot.agent.finding import RESULT, Finding
from labpilot.agent.notes import Notes
from labpilot.agent.state import State
from labpilot.agent.tools import Case

# One call: with more than six findings a reader ran out of time
# (api/tools/judging.py).
MOST_PROVED = 6

# The same findings, in the same order, each as it may be told after the check.
CheckFindings = Callable[[Case, Sequence[Finding]], Sequence[Finding]]


def to_prove(notes: Notes) -> tuple[int, ...]:
    """The numbers of the findings that the answer rests on, the first ones first."""
    return tuple(
        number
        for number, finding in notes.ordered
        if not finding.small and finding.kind != RESULT and number not in notes.repeats
    )[:MOST_PROVED]


def make_prove_node(
    load: Load, check: CheckFindings
) -> Callable[[State], dict[str, Any]]:
    def prove_node(state: State) -> dict[str, Any]:
        notes, numbers = state["notes"], to_prove(state["notes"])
        checked = check(case_of(state, load), [notes.findings[n] for n in numbers])
        found = list(notes.findings)
        for number, finding in zip(numbers, checked, strict=True):
            found[number] = finding
        return {"notes": replace(notes, findings=tuple(found))}

    return prove_node
