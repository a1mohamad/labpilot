from labpilot.agent.action import READ, Action
from labpilot.agent.place import Place
from labpilot.agent.tools.contracts import Case, Look
from labpilot.agent.work import Work

# A place bigger than this is not opened whole; the names inside it are listed.
READ_TOKENS = 3_000
NAMES_LISTED = 30


class ReadTool:
    """Opens a function, a class, a section, or a small file (no model)."""

    name = READ

    def run(self, action: Action, case: Case) -> Look:
        lines: list[str] = []
        opened: list[Place] = []
        for side, names in (("A", action.a), ("B", action.b)):
            work = case.works.get(side)
            for name in names if work is not None else ():
                place, line = _open(work, name)
                lines.append(line)
                if place is not None:
                    opened.append(place)
        if not lines:
            return Look("read: no place was named")
        return Look("; ".join(lines), tuple(opened))


def _open(work: Work, name: str) -> tuple[Place | None, str]:
    place = work.find(name)
    if place is None:
        return None, f"{work.side} has no place called {name!r}"
    if work.cost(place) <= READ_TOKENS:
        return place, f"read {place.label}"
    inside = [
        unit.name
        for unit in work.units_in(place.source)
        if not place.name or unit.name.startswith(place.name + ".")
    ]
    listed = ", ".join(inside[:NAMES_LISTED])
    more = " ..." if len(inside) > NAMES_LISTED else ""
    return None, f"{place.label} is too big to open whole; it holds: {listed}{more}"
