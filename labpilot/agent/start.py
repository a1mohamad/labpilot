from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from labpilot.agent.cases import Load, case_of
from labpilot.agent.first_round import fits_whole, reads_all
from labpilot.agent.need import DIFFER
from labpilot.agent.notes import Notes
from labpilot.agent.place import Place
from labpilot.agent.state import State, works_of
from labpilot.agent.work import Work, Works

COPY_CHECK = "copy check"


@dataclass(frozen=True, slots=True)
class Copied:
    """The copy check of a pair (D176). `same`: every file of B is identical to one of
    A. `places`: the functions around every change, when ALL files of B are copies."""

    line: str = ""
    same: bool = False
    places: tuple[Place, ...] = ()


# What is already known about these files, from every chat (D177).
Known = Callable[[State], Notes]
CheckCopies = Callable[[Works], Copied]


def _has_hole(work: Work) -> bool:
    return work.lines_missing > 0


def _hole(work: Work) -> str:
    return (
        f"{work.side} was stored by an older version, and about {work.lines_missing} "
        "of its lines are missing (pieces that are a copy of another file). So never "
        f"say that {work.side} does not do something. Uploading it again repairs it."
    )


def make_start_node(
    load: Load,
    check_copies: CheckCopies | None = None,
    known: Known | None = None,
) -> Callable[[State], dict[str, Any]]:
    """Step 4: a new investigation. Code writes what it knows; no model is asked.

    When every file of B is identical to a file of A, there is nothing to compare, so
    for "why do they differ" the first round is done here, by code.
    """

    def start_node(state: State) -> dict[str, Any]:
        case, need = case_of(state, load), state["need"]
        notes = known(state) if known is not None else Notes()
        holes = tuple(map(_hole, filter(_has_hole, case.works.values())))
        notes = replace(notes, failed=(*notes.failed, *holes))
        copies = Copied()
        if check_copies is not None and len(case.works) == 2:
            copies = check_copies(case.works)
        if copies.line:
            notes = notes.with_look(COPY_CHECK, copies.line).with_open(copies.places)
        if copies.same and need.wants == DIFFER:
            notes = replace(notes, checked=True)
        return {
            "notes": notes,
            # Written where the notes are made, so they never pass for the notes of a
            # file that came later (D210).
            "notes_of": works_of(state),
            "fits": fits_whole(case.works) or reads_all(need, case.works),
            "copied": bool(copies.places),
            "read_all": False,
            "wider": (),
            "reach": (),
            "turn": 0,
            "quiet": 0,
            "known": (0, 0),
        }

    return start_node
