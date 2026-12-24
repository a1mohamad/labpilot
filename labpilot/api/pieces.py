"""What code knows about the works of a question, made once and read by several steps:
the file maps, the settings that differ, the one-side lists, the copy check (D171)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from labpilot.agent import Claim, State, Work, Works
from labpilot.api.works import LoadedWorks
from labpilot.ingest import Side
from labpilot.prompts import (
    PlacedClaim,
    build_united,
    match_table,
    one_side_lists,
    work_pieces,
)
from labpilot.retrieval import FileCopy, check_copies

# How many characters of a claim's quote are looked for in its file.
QUOTE_CHARS = 60


class QuestionPieces:
    """The pieces of ONE question. Everything is made from the loaded works, so no
    step reads the database for them, and nothing is made twice."""

    def __init__(self, works: LoadedWorks) -> None:
        self._works = works
        self._maps: dict[str, str] = {}
        self._pairs: dict[tuple[str, str], tuple[str, str]] = {}
        self._copies: dict[tuple[str, str], tuple[FileCopy, ...]] = {}

    def file_map(self, work: Work, claims: Sequence[Claim] = ()) -> str:
        if work.artifact_id not in self._maps:
            placed = place_claims(claims, work.files) if work.is_text else ()
            self._maps[work.artifact_id] = build_united(work.files, placed)
        return self._maps[work.artifact_id]

    def settings(self, works: Works) -> str:
        """The settings with one name and two values ("" unless both are code)."""
        return self._compared(works)[0]

    def one_side(self, works: Works) -> str:
        """The names that only one side has ("" unless both are code)."""
        return self._compared(works)[1]

    def _compared(self, works: Works) -> tuple[str, str]:
        pair = _two_code_works(works)
        if pair is None:
            return "", ""
        a, b = pair
        key = (a.artifact_id, b.artifact_id)
        if key not in self._pairs:
            table = match_table(a.files, b.files)
            self._pairs[key] = table, one_side_lists(a.files, b.files)
        return self._pairs[key]

    def copies(self, works: Works) -> tuple[FileCopy, ...]:
        """What each file of B is: a copy, a changed copy, or new (D176)."""
        pair = _two_code_works(works)
        if pair is None:
            return ()
        a, b = pair
        key = (a.artifact_id, b.artifact_id)
        if key not in self._copies:
            self._copies[key] = check_copies(a.files, b.files)
        return self._copies[key]

    def text(self, state: State, sides: Sequence[Side], *, budget: int) -> str:
        """The WORK section of a prompt, for these sides, in about `budget` tokens."""
        works = self._works.of(state.get("a", ""), state.get("b", ""))
        summaries = {side: state.get(f"summary_{side.lower()}", "") for side in sides}
        claims = state.get("claims", ())
        maps = {
            side: self.file_map(works[side], claims if side == "A" else ())
            for side in sides
        }
        both = ""
        if len(sides) == 2:
            both = "\n\n".join(filter(None, self._compared(works)))
        return work_pieces(summaries, maps, both, budget=budget)


def _two_code_works(works: Works) -> tuple[Work, Work] | None:
    """The two works when both are code: only code is compared by its names."""
    a, b = works.get("A"), works.get("B")
    if a is None or b is None or a.is_text or b.is_text:
        return None
    return a, b


def place_claims(
    claims: Sequence[Claim], files: Mapping[str, str]
) -> tuple[PlacedClaim, ...]:
    """The claims with the file and the lines their quote is found at.

    A claim names its part ("[paper.md · part 3]"), not its lines. Its quote is
    copied from the part, so the first characters of the quote are looked for in the
    file whose name the part holds. A claim whose quote is not found is left out of
    the file map.
    """
    placed: list[PlacedClaim] = []
    for claim in claims:
        head = " ".join(claim.quote.split())[:QUOTE_CHARS]
        if not head:
            continue
        for source, text in files.items():
            if source not in claim.source:
                continue
            start = _line_with(text, head)
            if start:
                end = start + claim.quote.count("\n")
                placed.append((claim.text, source, start, end))
                break
    return tuple(placed)


def _line_with(text: str, head: str) -> int:
    """The first line (from 1) that holds `head`, spaces evened out; 0 if none.

    A quote that runs over two lines is found by its start, on the first line.
    """
    for wanted in (head, head[: QUOTE_CHARS // 2]):
        for number, line in enumerate(text.split("\n"), start=1):
            if wanted and wanted in " ".join(line.split()):
                return number
    return 0
