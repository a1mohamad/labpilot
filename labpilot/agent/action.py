from dataclasses import dataclass

from labpilot.agent._saved_value import with_tuples
from labpilot.agent.place import Place

# The seven tools (D173).
READ = "read"
TEXT_SEARCH = "text_search"
LINKS = "follow_links"
SEARCH = "search"
COMPARE = "compare"
BUG_CHECK = "bug_check"
ANALYZE = "analyze_results"
TOOLS = (READ, TEXT_SEARCH, LINKS, SEARCH, COMPARE, BUG_CHECK, ANALYZE)


@dataclass(frozen=True, slots=True)
class Action:
    """One thing the agent wants to do. `a` and `b` name places ("train.py" or
    "train.py::Trainer.fit"), `text` is what to search or what to look for. Code that
    starts an action itself (the first round) gives the `places` instead."""

    tool: str
    a: tuple[str, ...] = ()
    b: tuple[str, ...] = ()
    text: str = ""
    places: tuple[Place, ...] = ()

    def __post_init__(self) -> None:
        with_tuples(self)

    @property
    def key(self) -> str:
        """The same work has the same key, so it is never done twice (D179). The
        question behind a compare or a bug check is not part of it: the same code
        read again gives the same findings."""
        focus = "" if self.tool in (COMPARE, BUG_CHECK) else self.text
        named = {
            side: sorted({*names, *(p.name_for_a_model for p in self.on(side))})
            for side, names in (("A", self.a), ("B", self.b))
        }
        sides = (",".join(named["A"]), ",".join(named["B"]))
        return "|".join([self.tool, *sides, " ".join(focus.lower().split())])

    def on(self, side: str) -> tuple[Place, ...]:
        return tuple(place for place in self.places if place.side == side)

    @property
    def line(self) -> str:
        parts = [f"A: {', '.join(self.a)}" if self.a else ""]
        parts += [f"B: {', '.join(self.b)}" if self.b else ""]
        parts += [f'"{self.text}"' if self.text else ""]
        return f"{self.tool} ({'; '.join(p for p in parts if p)})"
