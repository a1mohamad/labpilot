"""What CODE knows before a model reads code: the start of the pack (D174, D176)."""

from __future__ import annotations

from collections.abc import Sequence

from labpilot.agent import CHECK, EXPLAIN, Case, Copied, Place, Works, without_repeats
from labpilot.api.pieces import QuestionPieces
from labpilot.prompts import cut, match_table, one_side_lists
from labpilot.retrieval import (
    CHANGED,
    IDENTICAL,
    NEW,
    FileCopy,
    reported_numbers,
)

# The start part is in EVERY turn, so each piece of it is short.
SUMMARY_TOKENS = 500
SETTINGS_TOKENS = 1_500
ONE_SIDE_TOKENS = 700
FILES_TOKENS = 500
CHANGES_TOKENS = 4_000
# Lines of one changed place that are shown, on each side.
CHANGE_LINES = 14


def copied(pieces: QuestionPieces, works: Works) -> Copied:
    copies = pieces.copies(works)
    kinds = [copy.kind for copy in copies]
    if not copies or all(kind == NEW for kind in kinds):
        return Copied()
    line = _copy_line(copies)
    if NEW in kinds:
        return Copied(line)
    if all(kind == IDENTICAL for kind in kinds):
        return Copied(line, same=True)
    return Copied(line, places=_changed_places(copies, works))


def _copy_line(copies: Sequence[FileCopy]) -> str:
    def named(kind: str) -> str:
        files = [copy.b_source for copy in copies if copy.kind == kind]
        more = f" and {len(files) - 6} more" if len(files) > 6 else ""
        return f"{len(files)} ({', '.join(files[:6])}{more})" if files else "0"

    return (
        f"copy check of the files of B: identical to a file of A: {named(IDENTICAL)}; "
        f"changed copies: {named(CHANGED)}; new files: {named(NEW)}"
    )


def _changed_places(copies: Sequence[FileCopy], works: Works) -> tuple[Place, ...]:
    a, b = works["A"], works["B"]
    places = []
    for copy in copies:
        for change in copy.changes:
            if change.a_start:
                places.append(a.around(copy.a_source, change.a_start, change.a_end))
            if change.b_start:
                places.append(b.around(copy.b_source, change.b_start, change.b_end))
            # A line that only one side has: show the same function on the other side.
            other = places[-1] if places else None
            if other is not None and not (change.a_start and change.b_start):
                work, source = (
                    (b, copy.b_source) if change.a_start else (a, copy.a_source)
                )
                twin = work.find(f"{source}::{other.name}") if other.name else None
                if twin is not None:
                    places.append(twin)
    return without_repeats(tuple(dict.fromkeys(places)))


def changes_text(copies: Sequence[FileCopy], works: Works, files: set[str]) -> str:
    """The changed lines of the copied files, A first and then B."""
    blocks = []
    for copy in copies:
        if copy.kind != CHANGED or copy.b_source not in files:
            continue
        blocks.append(f"{copy.b_source} is a changed copy of A's {copy.a_source}:")
        a_lines = works["A"].files[copy.a_source].split("\n")
        b_lines = works["B"].files[copy.b_source].split("\n")
        for n, change in enumerate(copy.changes, start=1):
            blocks.append(f"  change {n}")
            blocks += _lines("A", a_lines, change.a_start, change.a_end)
            blocks += _lines("B", b_lines, change.b_start, change.b_end)
    return cut("\n".join(blocks), CHANGES_TOKENS)


def _lines(side: str, lines: list[str], start: int, end: int) -> list[str]:
    if not start:
        return [f"    {side}: (nothing)"]
    shown = lines[start - 1 : end]
    more = ["    ..."] if len(shown) > CHANGE_LINES else []
    return [
        f"    {side}: {line}" for line in shown[:CHANGE_LINES] if line.strip()
    ] + more


def numbers_text(works: Works) -> str:
    """The numbers that the works report, copied. They answer "is B really worse?"
    before anybody explains why (D199)."""
    lines = [
        f"{side} ({source}): {line}"
        for side, work in works.items()
        for source, line in reported_numbers(work.full_files)
    ]
    if not lines:
        return ""
    head = "NUMBERS THAT THE WORKS REPORT (copied by code, it does not judge them):"
    return "\n".join([head, *lines])


class StartFacts:
    """The start part as text: once for the agent's turns, once for a comparison."""

    def __init__(self, pieces: QuestionPieces) -> None:
        self._pieces = pieces

    def for_turns(self, case: Case) -> str:
        blocks = []
        for side, work in case.works.items():
            summary = case.summaries.get(side, "").strip()
            if summary:
                blocks.append(f"What {side} is:\n{cut(summary, SUMMARY_TOKENS)}")
            files = cut("\n".join(work.files), FILES_TOKENS)
            blocks.append(f"The files of {side}:\n{files}")
        if len(case.works) == 2:
            copies = copied(self._pieces, case.works).line
            settings = cut(self._pieces.settings(case.works), SETTINGS_TOKENS)
            one_side = cut(self._pieces.one_side(case.works), ONE_SIDE_TOKENS)
            blocks += [copies, settings, one_side]
        blocks.append(numbers_text(case.works))
        return "\n\n".join(text for text in blocks if text.strip())

    def for_compare(self, works: Works, places: Sequence[Place]) -> str:
        """What code found in the FILES of these places only: the changed lines of a
        copy, else the settings that differ and the names of one side."""
        files = {side: {p.source for p in places if p.side == side} for side in works}
        changes = changes_text(self._pieces.copies(works), works, files["B"])
        if changes:
            return changes
        a, b = works["A"], works["B"]
        if a.is_text or b.is_text:
            return ""
        shown = [
            {
                source: work.files[source]
                for source in work.files
                if source in files[side]
            }
            for side, work in (("A", a), ("B", b))
        ]
        settings = cut(match_table(*shown), SETTINGS_TOKENS)
        # A name counts as missing only when the WHOLE other side does not have it.
        names = cut(one_side_lists(a.files, b.files), ONE_SIDE_TOKENS)
        return "\n\n".join(text for text in (settings, names) if text.strip())

    def for_answer(self, case: Case) -> str:
        """The table of the settings and the reported numbers: code writes them, so no
        value in the answer is made up. A fact or an explanation needs neither."""
        if case.wants in (CHECK, EXPLAIN):
            return ""
        blocks = [numbers_text(case.works)]
        if len(case.works) == 2:
            blocks.append(copied(self._pieces, case.works).line)
            blocks.append(self._pieces.settings(case.works))
        return "\n\n".join(text for text in blocks if text.strip())
