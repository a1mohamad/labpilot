"""The data files that the weekly job reads and writes, here and on its own branch.

A person works with them in the pull request: deleting a line refuses a model. This
module sees that (refused.py) and says where each file belongs in the repository.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from labpilot.llm.decisions import jobs as decision_jobs
from labpilot.llm.decisions import models as decision_models
from labpilot.llm.registry import added
from scripts.routing import history, names, refused
from scripts.routing._common import LLM

STATE = LLM / "registry" / "state.py"
RATINGS = LLM / "ratings.py"
# What the job writes, and where it belongs in the repository. publish.py commits them.
FILES = {
    "state.py": STATE,
    "ratings.py": RATINGS,
    "model_history.json": history.FILE,
    "added_models.jsonl": added.FILE,
    "strengths.jsonl": names.STRENGTHS,
    "decision_models.jsonl": decision_models.FILE,
    "decision_jobs.jsonl": decision_jobs.FILE,
    "refused_models.txt": refused.FILE,
}


@dataclass(slots=True)
class Files:
    """The data files of the job, on main or on its own branch."""

    data: dict
    added: tuple[added.AddedModel, ...] = ()
    strengths: dict[str, dict] = field(default_factory=dict)
    decisions: tuple[decision_models.Known, ...] = ()
    refused: set[str] = field(default_factory=set)
    seats: tuple[decision_jobs.Seat, ...] = ()

    def present(self) -> set[str]:
        """The keys (refused.py) of every line that is there."""
        return {
            *(refused.model_key(m.provider, m.model) for m in self.added),
            *(refused.strength_key(f) for f in self.strengths),
            *(refused.decision_key(d.provider, d.model) for d in self.decisions),
            *(refused.seat_key(s.job, s.provider, s.model) for s in self.seats),
        }


def files_here() -> Files:
    return Files(
        history.load(),
        added.load(),
        names.load_strengths(),
        decision_models.load(),
        refused.load(),
        decision_jobs.load(),
    )


def files_of_branch(folder: Path) -> Files | None:
    """The same files of the job's own branch. A person may have deleted a line there
    and closed the pull request. None: there is no such branch, or it cannot be read."""
    data_files = [name for name in FILES if not name.endswith(".py")]
    if not all((folder / name).exists() for name in data_files):
        return None  # a missing list must not look like a list with deleted lines
    try:
        return Files(
            history.load(folder / "model_history.json"),
            added.load(folder / "added_models.jsonl"),
            names.load_strengths(folder / "strengths.jsonl"),
            decision_models.load(folder / "decision_models.jsonl"),
            refused.load(folder / "refused_models.txt"),
            decision_jobs.load(folder / "decision_jobs.jsonl"),
        )
    except (ValueError, KeyError, TypeError):
        print("the files of the branch could not be read; going on without them")
        return None


def remember_deleted(here: Files, branch: Files | None) -> list[str]:
    """What a person deleted goes to the refused ones, in `here`. Returns it.

    The branch counts too, also what it refused in an earlier week: its pull request was
    perhaps closed, and then main knows nothing of it. Only what a person has allowed
    again on main is not taken from there."""
    gone = refused.deleted(here.data["offered"], here.present())
    if branch:
        allowed = set(here.data["refused"]) - here.refused
        on_branch = refused.deleted(branch.data["offered"], branch.present())
        gone |= (on_branch | (branch.refused - allowed)) - here.present()
    gone -= here.refused
    here.refused, offered = refused.after(here.refused, here.data["offered"], gone)
    here.data = {**here.data, "offered": offered, "refused": sorted(here.refused)}
    return sorted(gone)
