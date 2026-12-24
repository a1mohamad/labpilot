from dataclasses import dataclass

# The seven tools (D173).
READ = "read"
TEXT_SEARCH = "text_search"
LINKS = "follow_links"
SEARCH = "search"
COMPARE = "compare"
BUG_CHECK = "bug_check"
RESULTS = "analyze_results"
TOOLS = (READ, TEXT_SEARCH, LINKS, SEARCH, COMPARE, BUG_CHECK, RESULTS)


@dataclass(frozen=True, slots=True)
class Action:
    """One thing the agent wants to do. `a` and `b` name places ("train.py" or
    "train.py::Trainer.fit"), `text` is what to search or what to look for."""

    tool: str
    a: tuple[str, ...] = ()
    b: tuple[str, ...] = ()
    text: str = ""

    @property
    def key(self) -> str:
        """The same work has the same key, so it is never done twice (D179). The
        question behind a compare or a bug check is not part of it: the same code
        read again gives the same findings."""
        focus = "" if self.tool in (COMPARE, BUG_CHECK) else self.text
        sides = (",".join(sorted(self.a)), ",".join(sorted(self.b)))
        return "|".join([self.tool, *sides, " ".join(focus.lower().split())])

    @property
    def line(self) -> str:
        parts = [f"A: {', '.join(self.a)}" if self.a else ""]
        parts += [f"B: {', '.join(self.b)}" if self.b else ""]
        parts += [f'"{self.text}"' if self.text else ""]
        return f"{self.tool} ({'; '.join(p for p in parts if p)})"
