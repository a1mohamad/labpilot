"""What CODE knows before a model reads code: the start of the pack (D174, D176)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from labpilot.agent import (
    CHECK,
    EXPLAIN,
    Case,
    Copied,
    Notes,
    Place,
    Work,
    Works,
    fits_whole,
    without_repeats,
)
from labpilot.api.pieces import QuestionPieces
from labpilot.ingest import is_code
from labpilot.prompts import cut, match_table
from labpilot.retrieval import (
    CHANGED,
    IDENTICAL,
    NEW,
    FileCopy,
    is_config,
    only_in_a,
    reported_numbers,
)

# The start part is in EVERY turn, so each piece of it is short.
SUMMARY_TOKENS = 500
SETTINGS_TOKENS = 1_500
QUOTED_TOKENS = 2_500
ONE_SIDE_TOKENS = 700
FILES_TOKENS = 900
NAMES_SHOWN = 25
CHANGES_TOKENS = 4_000
# Lines of one changed place that are shown, on each side.
CHANGE_LINES = 14


def copied(pieces: QuestionPieces, works: Works) -> Copied:
    copies = pieces.copies(works)
    kinds = [copy.kind for copy in copies]
    if not copies or all(kind == NEW for kind in kinds):
        return Copied()
    a, b = works["A"].files, works["B"].files
    # Only code and settings: a README that B does not have changes no result.
    left_out = [
        source
        for source in only_in_a(a, b, copies)
        if is_code(source) or is_config(source)
    ]
    line = _copy_line(copies, left_out)
    if NEW in kinds:
        return Copied(line)
    if all(kind == IDENTICAL for kind in kinds):
        if left_out:
            return Copied(line)
        return Copied(line, same=True)
    return Copied(line, places=_changed_places(copies, works))


def _copy_line(copies: Sequence[FileCopy], left_out: Sequence[str]) -> str:
    def named(kind: str) -> str:
        return listed([copy.b_source for copy in copies if copy.kind == kind])

    def listed(files: Sequence[str]) -> str:
        more = f" and {len(files) - 6} more" if len(files) > 6 else ""
        return f"{len(files)} ({', '.join(files[:6])}{more})" if files else "0"

    return (
        f"copy check of the files of B: identical to a file of A: {named(IDENTICAL)}; "
        f"changed copies: {named(CHANGED)}; new files: {named(NEW)}"
        + (f"; only in A: {listed(left_out)}" if left_out else "")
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
        f"{side} ({one.source}): {one.text}"
        for side, work in works.items()
        for one in reported_numbers(work.full_files)
    ]
    if not lines:
        return ""
    head = "NUMBERS THAT THE WORKS REPORT (copied by code, it does not judge them):"
    return "\n".join([head, *lines])


def files_in(notes: Notes, side: str) -> set[str]:
    """The files of one side that this investigation is about."""
    found = [place for finding in notes.findings for place in finding.places]
    return {place.source for place in (*notes.open, *found) if place.side == side}


class StartFacts:
    """The start part as text: once for the agent's turns, once for a comparison, once
    for the answer. On a big pair only the files under investigation count."""

    def __init__(self, pieces: QuestionPieces) -> None:
        self._pieces = pieces

    def _settings(
        self, works: Works, files: Mapping[str, set[str]], *, quoted: bool = False
    ) -> str:
        """The settings that differ, in these files (all files when none is named)."""
        a, b = works["A"], works["B"]
        if a.is_text or b.is_text:
            return ""
        shown = [
            {name: text for name, text in work.files.items() if name in files[side]}
            or work.files
            for side, work in (("A", a), ("B", b))
        ]
        limit = QUOTED_TOKENS if quoted else SETTINGS_TOKENS
        return cut(match_table(*shown, quoted=quoted), limit)

    def for_turns(self, case: Case, notes: Notes) -> str:
        blocks = []
        about = {side: files_in(notes, side) for side in case.works}
        for side, work in case.works.items():
            summary = case.summaries.get(side, "").strip()
            if summary:
                blocks.append(f"What {side} is:\n{cut(summary, SUMMARY_TOKENS)}")
            blocks.append(f"The files of {side}:\n{_file_list(work, about[side])}")
        if len(case.works) == 2:
            blocks.append(copied(self._pieces, case.works).line)
            blocks.append(self._settings(case.works, about))
        blocks.append(numbers_text(case.works))
        return "\n\n".join(text for text in blocks if text.strip())

    def for_compare(self, works: Works, places: Sequence[Place]) -> str:
        """What code found in the FILES of these places only: the changed lines of a
        copy, else the settings that differ and the names of one side."""
        files = {side: {p.source for p in places if p.side == side} for side in works}
        changes = changes_text(self._pieces.copies(works), works, files["B"])
        if changes:
            return changes
        # A name counts as missing only when the WHOLE other side does not have it.
        names = cut(self._pieces.one_side(works), ONE_SIDE_TOKENS)
        # With their real lines: the values of a training script stand in a long list of
        # options that is often not among the pieces, and a model may only report what
        # it can quote (epochs 90 and 300 were left out for that, 2026-12-25).
        settings = self._settings(works, files, quoted=True)
        blocks = (settings, names if fits_whole(works) else "")
        return "\n\n".join(text for text in blocks if text.strip())

    def for_answer(self, case: Case, notes: Notes) -> str:
        """The table of the settings and the reported numbers: code writes them, so no
        value in the answer is made up. A fact or an explanation needs neither."""
        if case.wants in (CHECK, EXPLAIN):
            return ""
        blocks = [numbers_text(case.works)]
        if len(case.works) == 2:
            blocks.append(copied(self._pieces, case.works).line)
            files = {side: files_in(notes, side) for side in case.works}
            blocks.append(self._settings(case.works, files))
        return "\n\n".join(text for text in blocks if text.strip())


def _file_list(work: Work, about: set[str]) -> str:
    """The names of the files; for those under investigation also what is in them, so
    the agent can name a place."""
    lines = []
    for source in sorted(work.files, key=lambda name: name not in about):
        inside = ""
        if source in about:
            names = [place.name for place in work.units_in(source)]
            more = ", ..." if len(names) > NAMES_SHOWN else ""
            inside = f": {', '.join(names[:NAMES_SHOWN])}{more}" if names else ""
        lines.append(f"{source}{inside}")
    return cut("\n".join(lines), FILES_TOKENS)
