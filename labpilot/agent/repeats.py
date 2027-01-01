"""Findings that only say AGAIN what a known one says, in other words.

Several readers report the same fact with other lines and other words. Code compares
words and lines (`same` in notes.py) and sees 2 of 29 such repeats, so a small model is
asked (api/repeating.py). A repeat is only marked and never deleted: it is no news for
the loop, and no second problem for the answer.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Sequence
from dataclasses import replace

from labpilot.agent.finding import Finding
from labpilot.agent.notes import Notes

# (all findings in their order, the number of the first new one) -> the numbers of the
# new ones that say again what one before them says.
FindRepeats = Callable[[Sequence[Finding], int], Collection[int]]


def with_repeats(notes: Notes, since: int, find: FindRepeats) -> Notes:
    """The notes with the repeats marked among the findings from number `since` on."""
    first = max(since, 1)  # the very first finding can repeat nothing
    if len(notes.findings) <= first:
        return notes
    found = {n for n in find(notes.findings, first) if n >= first}
    return replace(notes, repeats=tuple(sorted({*notes.repeats, *found})))
