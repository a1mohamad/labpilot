"""What the writer of an answer left out, added by CODE (docs page 45).

Every proven finding that changes the result belongs into the answer. In the first runs
of the loop a small model told 4 of 17 such findings, because only these stood in "what
explains the question" (2026-12-31). No model is asked here: code compares the copied
lines and the telling words, and adds the rest as short lines.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Sequence

from labpilot._text import truncate
from labpilot.agent import BUGS, DIFFER, PROVEN, RESULT, Finding, Notes, Proof
from labpilot.ingest import Chunk
from labpilot.prompts import assign_ids

HEAD = "**Also found** (proven in the code, and not told above)"
# Only an answer to these wishes is a list of what was found.
LISTS_FINDINGS = (DIFFER, BUGS)
# So many of the telling words of a finding must stand in the answer. A guess.
SAID = 0.6
# A quote with fewer letters stands in many answers by chance ("lr = 1").
QUOTE_CHARS = 10
MOST_ADDED = 12
# A line of the list is a reminder, no second report.
WHAT_CHARS = 200
HOW_CHARS = 120
_CITED = re.compile(r'\[[AB]-\d+ "([^"\n]+)"\]')
_WORD = re.compile(r"[a-z][a-z0-9_]{3,}|\d+(?:\.\d+)?")


def _plain(text: str) -> str:
    return " ".join(text.split()).casefold()


def _tells(answer: str, words: str) -> bool:
    telling = set(_WORD.findall(words.casefold()))
    held = set(_WORD.findall(answer.casefold()))
    return bool(telling) and len(telling & held) >= SAID * len(telling)


def _quotes(answer: str, proofs: Sequence[Proof]) -> bool:
    whole = _plain(answer)
    # A writer often cites only a part of the line.
    cited = [_plain(part) for part in _CITED.findall(answer)]
    parts = [part for part in cited if len(part) >= QUOTE_CHARS]
    return any(
        (len(line) >= QUOTE_CHARS and line in whole) or any(p in line for p in parts)
        for line in (_plain(proof.quote) for proof in proofs)
    )


def left_out(answer: str, notes: Notes, others: Collection[int] = ()) -> list[Finding]:
    """The proven findings that matter and that the answer neither quotes nor tells.
    `others`: the numbers of those that are not about the question."""
    return [
        finding
        for number, finding in notes.ordered
        if finding.sure == PROVEN
        and number not in others
        and number not in notes.repeats
        and finding.kind != RESULT
        and not finding.small
        and not _quotes(answer, finding.proofs)
        and not _tells(answer, finding.what)
    ][:MOST_ADDED]


def _cited(proof: Proof, chunks: Sequence[Chunk]) -> str:
    """The line as a citation that the page can open, or as plain code."""
    for name, chunk in assign_ids(tuple(chunks)).items():
        same_file = (chunk.side, chunk.source) == (proof.place.side, proof.place.source)
        if same_file and proof.quote in " ".join(chunk.text.split()):
            return f'[{name} "{proof.quote}"]'
    return f"`{proof.quote}`"


def _line(finding: Finding, chunks: Sequence[Chunk]) -> str:
    what = truncate(finding.what, WHAT_CHARS).rstrip(".")
    how = f" {truncate(finding.how, HOW_CHARS).rstrip('.')}." if finding.how else ""
    lines = " ".join(_cited(proof, chunks) for proof in finding.proofs)
    return f"- {what}.{how} {lines}"


def completed(
    answer: str,
    notes: Notes,
    wants: str,
    chunks: Sequence[Chunk],
    others: Collection[int] = (),
) -> str:
    """The answer, and behind it the proven findings that it does not tell."""
    if wants not in LISTS_FINDINGS:
        return answer
    rows = [_line(finding, chunks) for finding in left_out(answer, notes, others)]
    return "\n".join([f"{answer.rstrip()}\n\n{HEAD}", *rows]) if rows else answer
