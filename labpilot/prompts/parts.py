"""The code pieces that a tool sends to a model, each with an id (D174).

A model never writes a line number: it names a piece by its id and copies a line, and
code finds the place. Under a piece stands what it is linked to: the value of a setting
it uses, and the names of the functions around it.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Part:
    """One piece: its label ("B train.py · Trainer.fit"), its code, its links."""

    label: str
    text: str
    links: tuple[str, ...] = ()


def parts_text(parts: Sequence[Part], letter: str) -> str:
    """The pieces as [B1], [B2] ...; "(nothing)" when there are none."""
    blocks = []
    for number, part in enumerate(parts, start=1):
        block = f"[{letter}{number}] {part.label}\n{part.text}"
        if part.links:
            block += f"\n(links of {letter}{number}: {'; '.join(part.links)})"
        blocks.append(block)
    return "\n\n".join(blocks) or "(nothing)"
