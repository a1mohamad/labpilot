"""What the planner chose to compare (D155), read from its plan by code.

The planner names files in two places: the "file" of each query, and the paths
in its focus lines ("A: src/train.py Trainer.fit | B: train.py fit | ..."). The
comparison reads those files whole. The names are as the model wrote them, so
`resolve_names` matches them to the stored files of a side.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from labpilot.agent.plan import Plan

# A word that looks like a path with a suffix: "src/train.py", "model.ipynb".
# It also takes "nn.Module" or "0.5"; those match no stored file and are dropped.
PATH = re.compile(r"[\w./-]+\.\w+")


@dataclass(frozen=True, slots=True)
class Chosen:
    """The question and the files the plan named on each side.

    It is built for one call and never stored, so it is not a checkpoint type.
    """

    question: str = ""
    named_a: tuple[str, ...] = ()
    named_b: tuple[str, ...] = ()

    def named(self, side: str) -> tuple[str, ...]:
        return self.named_a if side == "A" else self.named_b

    @property
    def empty(self) -> bool:
        return not (self.named_a or self.named_b)


NOTHING_CHOSEN = Chosen()


def _clean(name: str) -> str:
    return name.strip().strip("`'\"").removeprefix("./").strip("/")


def named_in_plan(plan: Plan, side: str) -> tuple[str, ...]:
    """The file names the plan gives for one side, first seen first."""
    names = [q.file for q in plan.queries if q.side == side and q.file]
    for line in plan.focus:
        found = re.search(rf"\b{side}:\s*([^|]+)", line)
        if found:
            names += PATH.findall(found[1])
    cleaned = (_clean(name) for name in names)
    return tuple(dict.fromkeys(name for name in cleaned if name))


def chosen_of(question: str, plan: Plan | None) -> Chosen:
    if plan is None:
        return Chosen(question=question)
    return Chosen(
        question=question,
        named_a=named_in_plan(plan, "A"),
        named_b=named_in_plan(plan, "B"),
    )


def resolve_names(names: Iterable[str], sources: Iterable[str]) -> tuple[str, ...]:
    """The stored files the names point to, in the order of the names.

    A name matches a file when it is the same path, or the end of its path
    ("train.py" names "src/train.py"), or longer than it (a model that added a
    folder the upload does not have). A short name may match several files.
    """
    stored = list(sources)
    out: list[str] = []
    for name in names:
        for source in stored:
            same = source == name
            inside = source.endswith("/" + name) or name.endswith("/" + source)
            if (same or inside) and source not in out:
                out.append(source)
    return tuple(out)
