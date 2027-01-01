from dataclasses import dataclass

from labpilot.agent._saved_value import with_tuples


@dataclass(frozen=True, slots=True)
class Guess:
    """A guess of the agent that worked without jobs. Chats that were saved before
    2026-12-31 hold some, and nothing else reads them."""

    text: str
    status: str = "open"
    why: str = ""
    findings: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        with_tuples(self)
