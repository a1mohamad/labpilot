"""One side of a question, read ONCE: its files, its links, and where things are.

Every step gets its code from here, so no step reads code on its own path (V39).
A `Work` lives for one question and is never in the saved state: a side may be up to
20 MB (D174).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from functools import cached_property

from labpilot.agent._quote import has_quote
from labpilot.agent.action import Action
from labpilot.agent.place import Place
from labpilot.ingest import Chunk, Side, file_texts, is_text_side, without_outputs
from labpilot.retrieval import (
    Link,
    SideLinks,
    Unit,
    find_unit,
    lines_of,
    unit_at,
    units_of,
)
from labpilot.tokens import estimate_tokens

# How a model names a place: "train.py::Trainer.fit".
SEPARATOR = "::"


class Work:
    def __init__(self, side: Side, artifact_id: str, chunks: Sequence[Chunk]) -> None:
        self.side = side
        self.artifact_id = artifact_id
        self.chunks = tuple(chunks)
        # With the outputs of a notebook: only the results tool reads them.
        self.full_files = file_texts(self.chunks)
        self.files: Mapping[str, str] = {
            source: without_outputs(text) for source, text in self.full_files.items()
        }
        self._units_of: dict[str, tuple[Unit, ...]] = {}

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
        text = named.strip().replace(" · ", SEPARATOR)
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

    def places_for(self, action: Action) -> tuple[Place, ...]:
        """The places an action means on this side."""
        names = action.a if self.side == "A" else action.b
        return action.on(self.side) or self.find_all(names)

    def is_whole(self, places: Sequence[Place]) -> bool:
        """Do these places hold every file of this side, from start to end?"""
        return set(self.whole()) <= set(places)

    def quoted(self, quote: str, near: Sequence[Place] = ()) -> Place | None:
        """Where a quoted line really stands: in the places the model read first, then
        anywhere on this side. None means that the quote was made up."""
        spots = [(p.source, p.start, p.end) for p in near if p.source in self.files]
        spots += [(source, 1, text.count("\n") + 1) for source, text in self._texts()]
        for source, start, end in spots:
            lines = self.files[source].split("\n")[start - 1 : end]
            if not has_quote("\n".join(lines), quote):
                continue
            first = next(
                (n for n, line in enumerate(lines, start) if has_quote(line, quote)),
                None,
            )
            if first is not None:
                return self.around(source, first, first)
            # A quote that runs over several lines: place it by its first line.
            head = quote.strip().split("\n")[0]
            at = next(
                (n for n, line in enumerate(lines, start) if has_quote(line, head)),
                start,
            )
            return self.around(source, at, at)
        return None

    def _texts(self) -> list[tuple[str, str]]:
        return list(self.files.items())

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

    def units_in(self, source: str) -> tuple[Place, ...]:
        """Every function, class, cell or section of a file, as places."""
        return tuple(self._place(source, unit) for unit in self._units(source))

    def chunks_at(self, places: Iterable[Place]) -> tuple[Chunk, ...]:
        """The stored parts that hold these places, in their stored order. The answer
        cites parts, and the page resolves a citation against the same parts."""
        spots = [p for p in places if p.side == self.side]
        return tuple(
            chunk
            for chunk in self.chunks
            if any(
                chunk.source == p.source
                and chunk.start_line <= p.end
                and p.start <= chunk.end_line
                for p in spots
            )
        )


Works = Mapping[Side, Work]
