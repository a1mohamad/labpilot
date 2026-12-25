"""TEXT SEARCH: every place that holds an exact text, on a WHOLE side (D173).

The files of a side are already rebuilt in memory, so this is plain Python and no
SQL. It is the only way to say "A does not do X": the whole side was searched. A
common word would fill the answer, so only some places are shown, and the result
always says how many are not.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

# How much is shown (SHERLOC shows the same: 3 places a file, 5 files).
PLACES_A_FILE = 3
FILES_SHOWN = 5
LINE_CHARS = 160


@dataclass(frozen=True, slots=True)
class Hit:
    source: str
    line: int
    text: str


@dataclass(frozen=True, slots=True)
class TextHits:
    """The places shown, and the count of ALL places and files."""

    wanted: str
    shown: tuple[Hit, ...]
    places: int
    files: int

    @property
    def nothing(self) -> bool:
        return self.places == 0

    @property
    def not_shown(self) -> int:
        return self.places - len(self.shown)


def _pattern(wanted: str) -> re.Pattern[str]:
    """The text itself, with any spaces between its words. A plain name matches as
    a whole word, so `lr` does not find `already`."""
    words = [re.escape(word) for word in wanted.split()]
    body = r"\s+".join(words)
    if re.fullmatch(r"\w+", wanted.strip()):
        body = rf"(?<![A-Za-z0-9]){body}(?![A-Za-z0-9])"
    return re.compile(body, re.IGNORECASE)


# The words of a name: "LabelSmoothing" and "label_smoothing" have the same two.
_NAME_WORDS = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")


def file_with(files: Mapping[str, str], wanted: str) -> str:
    """A file that holds this name, written in any usual way; "" when none does.

    Before anybody says "this side never does it", the other spellings count too: a
    model asked for "label smoothing" and the code said `label_smoothing` (2026-12-25).
    """
    hits = text_search(files, wanted)
    if not hits.nothing:
        return hits.shown[0].source
    words = _NAME_WORDS.findall(wanted)
    if len(words) < 2:
        return ""
    loose = re.compile(r"[\s_\-]*".join(map(re.escape, words)), re.IGNORECASE)
    return next((source for source, text in files.items() if loose.search(text)), "")


def text_search(files: Mapping[str, str], wanted: str) -> TextHits:
    """Where `wanted` stands in `files`, the files with the most places first."""
    if not wanted.strip():
        raise ValueError("a text search needs a text")
    pattern = _pattern(wanted)
    by_file: dict[str, list[Hit]] = {}
    for source, text in files.items():
        hits = [
            Hit(source, number, line.strip()[:LINE_CHARS])
            for number, line in enumerate(text.split("\n"), start=1)
            if pattern.search(line)
        ]
        if hits:
            by_file[source] = hits
    ordered = sorted(by_file.values(), key=lambda hits: -len(hits))
    shown = [hit for hits in ordered[:FILES_SHOWN] for hit in hits[:PLACES_A_FILE]]
    return TextHits(
        wanted=wanted.strip(),
        shown=tuple(shown),
        places=sum(len(hits) for hits in ordered),
        files=len(ordered),
    )
