from dataclasses import dataclass
from typing import Literal

from labpilot.ingest import Side


@dataclass(frozen=True, slots=True)
class Query:
    side: Side
    text: str
    # D155: the file that holds the place this query looks for, as the planner
    # copied it from the file map, or "" when it did not name one.
    file: str = ""


@dataclass(frozen=True, slots=True)
class Plan:
    steps: tuple[str, ...]
    queries: tuple[Query, ...]
    source: Literal["planner", "default"] = "planner"
    # One short question for the person, or "" (D109). The planner writes it.
    ask: str = ""
    about: str = "both"
    files: bool = True
    fresh: bool = False
    # D155: what the planner will compare, one line per part:
    # "A: <file> <place> | B: <file> <place> | <what may differ>".
    focus: tuple[str, ...] = ()
