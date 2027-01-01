"""One side of a question, read ONCE: its files, its links, and where things are.

Every step gets its code from here, so no step reads code on its own path (V39).
A `Work` lives for one question and is never in the saved state: a side may be up to
20 MB (D174).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from functools import cached_property
from pathlib import PurePosixPath

from labpilot.agent._quote import has_quote, quote_forms, quoted_lines
from labpilot.agent.action import Action
from labpilot.agent.finding import Proof
from labpilot.agent.place import Place
from labpilot.ingest import (
    Chunk,
    Side,
    file_texts,
    is_text_side,
    missing_lines,
    readable_outputs,
    without_outputs,
)
from labpilot.retrieval import (
    PARENT,
    USES,
    DefaultsInUse,
    Link,
    SideLinks,
    Unit,
    blocks_of,
    find_unit,
    lines_of,
    pieces_of,
    unit_at,
    units_of,
)
from labpilot.tokens import estimate_tokens

# How a model names a place: "train.py::Trainer.fit".
SEPARATOR = "::"
# How many places a question opens by their names, and the names that are also everyday
# words: "test accuracy" does not mean test.py.
CALLED = 2
EVERYDAY = frozenset(
    """a b code data eval test tests train training main model models run results
    config utils base common setup init app api core""".split()
)
_WORD = re.compile(r"[A-Za-z_]\w{2,}")
# The file map shows a place with its lines ("cell 17 L386-413"), and a model copies
# them.
_ITS_LINES = re.compile(r"\s*\(?L\d+(?:-L?\d+)?\)?\s*$")
# A quote with fewer letters and digits than this is no proof ("x=1" has two).
PROOF_LETTERS = 2
_LETTERS = re.compile(r"\w")
# About how big one part of an answer is: a function or two.
PART_TOKENS = 700


class Work:
    def __init__(
        self,
        side: Side,
        artifact_id: str,
        chunks: Sequence[Chunk],
        texts: Mapping[str, str] | None = None,
    ) -> None:
        """`texts` are the whole files. A work that was stored before they were kept has
        none: its files are rebuilt from the chunks, and may have holes."""
        self.side = side
        self.artifact_id = artifact_id
        self.chunks = tuple(chunks)
        self.rebuilt = not texts
        # Lines that are missing for sure. A step may not say "it never does it" then.
        self.lines_missing = missing_lines(self.chunks) if self.rebuilt else 0
        # With the outputs of a notebook: only the results tool reads them.
        held = texts or file_texts(self.chunks)
        self.full_files = {
            source: readable_outputs(text) if source.endswith(".ipynb") else text
            for source, text in held.items()
        }
        self.files: Mapping[str, str] = {
            source: without_outputs(text) for source, text in self.full_files.items()
        }
        self._units_of: dict[str, tuple[Unit, ...]] = {}
        self._blocks_of: dict[str, tuple[Unit, ...]] = {}

    @cached_property
    def is_text(self) -> bool:
        """A paper, a standard or a report, not code (D166)."""
        return is_text_side(self.files.items())

    @cached_property
    def tokens(self) -> int:
        return sum(estimate_tokens(text) for text in self.files.values())

    @cached_property
    def _links(self) -> SideLinks:
        return SideLinks(self.files)

    def _units(self, source: str) -> tuple[Unit, ...]:
        """The units of a file, read once: a big file is asked for many places."""
        if source not in self._units_of:
            self._units_of[source] = units_of(source, self.files[source])
        return self._units_of[source]

    # ---- places

    def whole(self) -> tuple[Place, ...]:
        """Every file as one place."""
        return tuple(self._file(source) for source in self.files)

    def _file(self, source: str) -> Place:
        return Place(self.side, source, 1, self.files[source].count("\n") + 1)

    def _place(self, source: str, unit: Unit) -> Place:
        return Place(self.side, source, unit.start, unit.end, unit.name)

    def around(self, source: str, start: int, end: int) -> Place:
        """The whole function, class or section around some lines (D174)."""
        unit = unit_at(self._units(source), self.files[source], start, end)
        return self._place(source, unit)

    def of_chunk(self, chunk: Chunk) -> Place:
        return self.around(chunk.source, chunk.start_line, chunk.end_line)

    def sources_named(self, name: str) -> tuple[str, ...]:
        """The files a model means: the same path, the end of a path, or a path with
        a folder too many. The closest ones first."""
        wanted = name.strip().strip("`'\"").removeprefix("./").strip("/")
        if not wanted:
            return ()
        if wanted in self.files:
            return (wanted,)
        hits = [
            source
            for source in self.files
            if source.endswith("/" + wanted) or wanted.endswith("/" + source)
        ]
        return tuple(sorted(hits, key=len))

    def find(self, named: str) -> Place | None:
        """The place a model names: "file", "file::function" or "function"."""
        text = _ITS_LINES.sub("", named.strip().replace(" · ", SEPARATOR))
        if text[:2] in (f"{self.side} ", f"{self.side}:"):
            text = text[2:].strip()
        path, _, unit_name = text.partition(SEPARATOR)
        sources = self.sources_named(path)
        if sources and not unit_name.strip():
            return self._file(sources[0])
        wanted = unit_name.strip() or path.strip()
        for source in sources or tuple(self.files):
            unit = find_unit(self._units(source), wanted)
            if unit is not None:
                return self._place(source, unit)
        return None

    def find_all(self, names: Iterable[str]) -> tuple[Place, ...]:
        found = (self.find(name) for name in names)
        return tuple(place for place in found if place is not None)

    def called_in(self, question: str) -> tuple[Place, ...]:
        """What the person names in the question: a file by its name ("my PPO" is
        ppo.py), or a class or function whose name can only be code. At most two."""
        words = dict.fromkeys(_WORD.findall(question))
        stems = {w.lower() for w in words} - EVERYDAY
        files = [s for s in self.files if PurePosixPath(s).stem.lower() in stems]
        found = [self._file(source) for source in sorted(files, key=len)]
        for word in words:
            if "_" in word.strip("_") or re.search(r"[a-z][A-Z]", word):
                units = (u for s in self.files for u in self.units_in(s))
                hit = next((u for u in units if u.name.split(".")[-1] == word), None)
                found += [hit] if hit is not None else []
        return tuple(found[:CALLED])

    def places_for(self, action: Action) -> tuple[Place, ...]:
        """The places an action means on this side."""
        names = action.a if self.side == "A" else action.b
        return action.on(self.side) or self.find_all(names)

    def is_whole(self, places: Sequence[Place]) -> bool:
        """Do these places hold every file of this side, from start to end?"""
        return set(self.whole()) <= set(places)

    def quoted(self, quote: str, near: Sequence[Place] = ()) -> Place | None:
        """Where a quoted line really stands: in the places the model read first, then
        in the same files, then anywhere on this side (many scripts of one repository
        share their lines). None means that the quote was made up."""
        mine = [place for place in near if place.source in self.files]
        spots = [(p.source, p.start, p.end) for p in mine]
        others = dict.fromkeys([*(p.source for p in mine), *self.files])
        spots += [(s, 1, self.files[s].count("\n") + 1) for s in others]
        for source, start, end in spots:
            held = quoted_lines(self.files[source].split("\n")[start - 1 : end], quote)
            if held is not None:
                return self.around(source, start + held[0], start + held[1])
        return None

    def proof(self, line: str, near: Sequence[Place] = ()) -> Proof | None:
        """The line that a model quotes, with its place; None when it is nowhere, and
        when it is so short that every line holds it: a ")" proves nothing."""
        if len(_LETTERS.findall(line)) < PROOF_LETTERS:
            return None
        for wanted in quote_forms(line):
            place = self.quoted(wanted, near)
            if place is not None:
                return Proof(place, " ".join(wanted.split()))
        return None

    @cached_property
    def _defaults(self) -> DefaultsInUse:
        return DefaultsInUse(self.files)

    def replaced(self, proof: Proof) -> str:
        """Who sets the quoted default to another value, or "" (DefaultsInUse)."""
        place = proof.place
        lines = self.files[place.source].split("\n")[place.start - 1 : place.end]
        for number, line in enumerate(lines, start=place.start):
            if " ".join(line.split()) == proof.quote:
                if found := self._defaults.replaced(place.source, number):
                    return found
        return ""

    # ---- code

    def text(self, place: Place) -> str:
        """The code of a place; for a place inside the outputs of a notebook, the
        outputs."""
        code = lines_of(self.files[place.source], place.start, place.end)
        if code.strip():
            return code
        return lines_of(self.full_files[place.source], place.start, place.end)

    def reported(self, line: str) -> Place | None:
        """Where a reported line stands, the outputs of a notebook included."""
        for source, text in self.full_files.items():
            for number, held in enumerate(text.split("\n"), start=1):
                if has_quote(held, line):
                    last = text.count("\n") + 1
                    around = (max(1, number - 2), min(last, number + 2))
                    return Place(self.side, source, *around)
        return None

    def cost(self, place: Place) -> int:
        return estimate_tokens(self.text(place))

    def links(self, place: Place) -> tuple[Link, ...]:
        return self._links.of(place.source, place.start, place.end)

    def behind(self, places: Iterable[Place]) -> tuple[Place, ...]:
        """The functions and the classes of this work that the code of these places
        uses: where the reason stands that a line is right although it looks wrong."""
        used = (
            self.around(link.source, link.line, link.line)
            for place in places
            for link in self.links(place)
            if link.kind in (USES, PARENT)
        )
        return tuple(dict.fromkeys(used))

    def units_in(self, source: str) -> tuple[Place, ...]:
        """Every function, class, cell or section of a file, as places."""
        return tuple(self._place(source, unit) for unit in self._units(source))

    def pieces(self) -> tuple[Place, ...]:
        """Every function, section or block of this side, no line in two of them."""
        return tuple(
            self._place(source, piece)
            for source, text in self.files.items()
            for piece in pieces_of(self._units(source), text)
        )

    def split(self, source: str, limit: int) -> tuple[Place, ...]:
        """A whole file in places of about `limit` tokens, cut at the start of functions
        where that is possible. Every line is in exactly one of them."""
        blocks = blocks_of(self._units(source), self.files[source], limit=limit)
        return tuple(self._place(source, block) for block in blocks)

    def piece_at(self, source: str, line: int, limit: int) -> Place:
        """The function around a line, or of a function over `limit` tokens the part of
        it that holds the line."""
        whole = self.around(source, line, line)
        if self.cost(whole) <= limit:
            return whole
        parts = self.split(source, limit)
        return next((p for p in parts if p.start <= line <= p.end), whole)

    def parts_about(
        self, place: Place, words: str, *, limit: int, most: int
    ) -> tuple[Place, ...]:
        """The parts of a place that is too big to open, those in which most of these
        words stand first. A word that stands in every part tells nothing."""
        parts = [
            part
            for part in self.split(place.source, limit)
            if part.start <= place.end and place.start <= part.end
        ]
        wanted = {word.lower() for word in _WORD.findall(words)}
        held = [{w.lower() for w in _WORD.findall(self.text(p))} for p in parts]
        rare = {
            word: 1 / count
            for word in wanted
            if 0 < (count := sum(word in one for one in held)) < max(2, len(parts))
        }
        score = [sum(rare.get(word, 0) for word in one) for one in held]
        order = sorted(range(len(parts)), key=lambda n: (-score[n], n))
        return tuple(parts[n] for n in order if score[n] > 0)[:most]

    def inside(self, place: Place) -> tuple[Place, ...]:
        """The functions, classes, cells or sections that lie in a bigger place."""
        units = self.units_in(place.source)
        return tuple(unit for unit in units if place.covers(unit) and unit != place)

    # ---- the parts an answer cites

    def _blocks(self, source: str) -> tuple[Unit, ...]:
        if source not in self._blocks_of:
            text = self.full_files[source]
            units = self._units(source)
            self._blocks_of[source] = blocks_of(units, text, limit=PART_TOKENS)
        return self._blocks_of[source]

    def parts_at(self, places: Iterable[Place]) -> tuple[Chunk, ...]:
        """The parts that hold these places, whole and verbatim, in the order of the
        files. An answer cites them, and the page resolves a citation against them."""
        spots: dict[str, list[Place]] = {}
        for place in places:
            if place.side == self.side and place.source in self.files:
                spots.setdefault(place.source, []).append(place)
        parts = [
            (source, block)
            for source in self.files
            for block in (self._blocks(source) if source in spots else ())
            if any(p.start <= block.end and block.start <= p.end for p in spots[source])
        ]
        return tuple(
            Chunk(
                text=lines_of(self.full_files[source], block.start, block.end),
                source=source,
                start_line=block.start,
                end_line=block.end,
                side=self.side,
                artifact_id=self.artifact_id,
                chunk_index=number,
                header=f"[{source}{f' · {block.name}' if block.name else ''}]",
            )
            for number, (source, block) in enumerate(parts)
        )

    @cached_property
    def part_count(self) -> int:
        return sum(len(self._blocks(source)) for source in self.files)


Works = Mapping[Side, Work]
