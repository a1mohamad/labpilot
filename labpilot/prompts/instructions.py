from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Instructions:
    name: str
    header: str
    closing: str
