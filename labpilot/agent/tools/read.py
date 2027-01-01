from labpilot.agent.action import READ, Action
from labpilot.agent.place import Place
from labpilot.agent.tools.contracts import Case, Look
from labpilot.agent.work import Work

# A place bigger than this is not opened whole.
READ_TOKENS = 3_000
# Then its parts are opened in which the words of the action stand: about how big one
# is, and how many.
PART_TOKENS = 1_200
PARTS_OPENED = 3
NAMES_LISTED = 30


class ReadTool:
    """Opens a function, a class, a section, or a small file (no model). Of a bigger
    place the parts are opened that hold the `text` of the action."""

    name = READ

    def run(self, action: Action, case: Case) -> Look:
        lines: list[str] = []
        opened: list[Place] = []
        for side, names in (("A", action.a), ("B", action.b)):
            work = case.works.get(side)
            for name in names if work is not None else ():
                places, line = _open(work, name, action.text)
                lines.append(line)
                opened += places
        if not lines:
            return Look("read: no place was named")
        return Look("; ".join(lines), tuple(dict.fromkeys(opened)))


def _open(work: Work, name: str, words: str) -> tuple[tuple[Place, ...], str]:
    place = work.find(name)
    if place is None:
        return (), f"{work.side} has no place called {name!r}"
    if work.cost(place) <= READ_TOKENS:
        return (place,), f"read {place.label}"
    parts = work.parts_about(place, words, limit=PART_TOKENS, most=PARTS_OPENED)
    if parts:
        return parts, f"read {len(parts)} part(s) of {place.label}"
    inside = [
        unit.name
        for unit in work.units_in(place.source)
        if not place.name or unit.name.startswith(place.name + ".")
    ]
    listed = ", ".join(inside[:NAMES_LISTED])
    more = " ..." if len(inside) > NAMES_LISTED else ""
    return (), f"{place.label} is too big to open whole; it holds: {listed}{more}"
