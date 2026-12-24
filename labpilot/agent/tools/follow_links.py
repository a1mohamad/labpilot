from labpilot.agent.action import LINKS, Action
from labpilot.agent.place import Place
from labpilot.agent.tools.contracts import Case, Look
from labpilot.agent.work import Work
from labpilot.retrieval import link_line

# How many linked pieces are opened, and how big one may be.
OPENED = 3
OPEN_TOKENS = 2_000


class FollowLinksTool:
    """Opens what a piece uses, its parent class and who uses it (no model)."""

    name = LINKS

    def run(self, action: Action, case: Case) -> Look:
        lines: list[str] = []
        opened: list[Place] = []
        for side, names in (("A", action.a), ("B", action.b)):
            work = case.works.get(side)
            for name in names if work is not None else ():
                line, places = _follow(work, name)
                lines.append(line)
                opened += places
        if not lines:
            return Look("follow_links: no place was named")
        return Look("; ".join(lines), tuple(opened))


def _follow(work: Work, name: str) -> tuple[str, list[Place]]:
    place = work.find(name)
    if place is None:
        return f"{work.side} has no place called {name!r}", []
    links = work.links(place)
    if not links:
        return f"{place.label} links to nothing else in {work.side}", []
    # A setting shows its value in the line; only code is opened.
    targets = [
        work.around(link.source, link.line, link.line)
        for link in links
        if link.source and not link.value
    ]
    small = [
        target
        for target in dict.fromkeys(targets)
        if not place.covers(target) and work.cost(target) <= OPEN_TOKENS
    ]
    listed = ", ".join(link_line(link) for link in links)
    return f"links of {place.label}: {listed}", small[:OPENED]
