import psycopg

from labpilot.agent import SEARCH, Action, Case, Look, Place, Work
from labpilot.api.side_search import search_side

# Chunks one search of the agent brings, for a side.
CHUNKS = 5
# A found chunk is widened to its function; one bigger than this is not opened.
OPEN_TOKENS = 2_500


class SearchTool:
    """Search by meaning and words, inside the named files or on the whole side."""

    name = SEARCH

    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def run(self, action: Action, case: Case) -> Look:
        if not action.text.strip():
            return Look("search: no text was given")
        lines: list[str] = []
        opened: list[Place] = []
        for side, names in (("A", action.a), ("B", action.b)):
            work = case.works.get(side)
            # No side named means both.
            if work is None or not (names or not (action.a or action.b)):
                continue
            line, places = self._on_side(work, names, action.text)
            lines.append(line)
            opened += places
        return Look(
            f'search "{action.text.strip()}": ' + "; ".join(lines), tuple(opened)
        )

    def _on_side(
        self, work: Work, names: tuple[str, ...], text: str
    ) -> tuple[str, list[Place]]:
        # "train.py::fit" names a file too: the search is inside whole files.
        files = [
            source
            for name in names
            for source in work.sources_named(name.split("::")[0])[:1]
        ]
        chunks = search_side(
            self._conn, work, [text], sources=files or None, limit=CHUNKS
        )
        places = [
            place
            for place in dict.fromkeys(work.of_chunk(chunk) for chunk in chunks)
            if work.cost(place) <= OPEN_TOKENS
        ]
        if not places:
            return f"nothing found in {work.side}", []
        listed = ", ".join(f"{p.source} · {p.name or 'top level'}" for p in places)
        return f"{work.side}: {listed}", places
