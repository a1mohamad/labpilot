"""Bench results that STAND IN for a task the bench has not measured yet.

A new task with no line in ACCURACY (accuracy.py, written by a script) would be
ordered by strength guesses alone, so it reads the bench of the closest task it
replaces. "compare" (answer v2, D155) does the audit's job: it reads both sides
and lists the differences. Slice 13 measures it on its own; then its entry here
is removed and its line goes to ACCURACY through the bench script.
"""

from __future__ import annotations

from labpilot.llm.accuracy import ACCURACY

# "claims_rank" (D167) reads a summary and a list and orders it, like the
# planner, so it reads the planner's bench until slice 13 measures it.
BENCH_OF = {"compare": "audit", "claims_rank": "plan"}


def bench(task_name: str) -> dict[str, tuple[float, float, int]]:
    """The bench results that stand for this task (its own, or BENCH_OF's)."""
    return ACCURACY.get(task_name) or ACCURACY.get(BENCH_OF.get(task_name, ""), {})
