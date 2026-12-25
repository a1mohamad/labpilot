from dataclasses import dataclass

from labpilot.ingest import Side


@dataclass(frozen=True, slots=True)
class Place:
    """Some lines of one file of one side. It holds NO code: the saved chat keeps
    places, and the code is read again when a prompt needs it (D174)."""

    side: Side
    source: str
    start: int
    end: int
    name: str = ""

    @property
    def label(self) -> str:
        """What a model and a person read: never a line number (D174)."""
        named = f" · {self.name}" if self.name else ""
        return f"{self.side} {self.source}{named}"

    @property
    def name_for_a_model(self) -> str:
        """How a model may name this place in its next action."""
        return f"{self.source}::{self.name}" if self.name else self.source

    def covers(self, other: "Place") -> bool:
        return (
            self.side == other.side
            and self.source == other.source
            and self.start <= other.start
            and other.end <= self.end
        )


def without_repeats(places: tuple[Place, ...]) -> tuple[Place, ...]:
    """Each place once: one that lies inside another place is left out."""
    kept: list[Place] = []
    for place in places:
        if any(other.covers(place) for other in kept):
            continue
        kept = [other for other in kept if not place.covers(other)]
        kept.append(place)
    return tuple(kept)
