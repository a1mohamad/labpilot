"""Read the test cases of `test_cases/questions`. The one door for every script.

A case is a folder with `A/`, `B/` or both, a `case.json` (what it is, where it comes
from, its questions) and its answers: `key.json`, or `key.sealed` for a closed group.
A sealed key is the same JSON, packed, so that nobody reads it by accident in a search.
A chat question is a case without A and B.
"""

from __future__ import annotations

import base64
import json
import zlib
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUESTIONS = ROOT / "test_cases" / "questions"
SIDES = ("A", "B")
CHAT = "chat"


@dataclass(frozen=True)
class Case:
    folder: Path

    @property
    def name(self) -> str:
        return self.folder.name

    @property
    def group(self) -> str:
        """development, handmade, closed/group_1, ..."""
        return self.folder.parent.relative_to(QUESTIONS).as_posix()

    @cached_property
    def about(self) -> dict:
        return json.loads((self.folder / "case.json").read_text(encoding="utf-8"))

    @property
    def id(self) -> str:
        return self.about["id"]

    @property
    def is_handmade(self) -> bool:
        return self.folder.parent.name == "handmade"

    @property
    def is_chat(self) -> bool:
        return self.about.get("kind") == CHAT

    @property
    def sealed(self) -> bool:
        return (self.folder / "key.sealed").exists()

    @cached_property
    def key(self) -> dict:
        """The answers. For scoring only: never for a prompt."""
        if self.sealed:
            return unseal((self.folder / "key.sealed").read_text(encoding="ascii"))
        return json.loads((self.folder / "key.json").read_text(encoding="utf-8"))

    def files(self, letter: str) -> dict[str, Path]:
        side = self.folder / letter
        if not side.is_dir():
            return {}
        found = (p for p in sorted(side.rglob("*")) if p.is_file())
        return {p.relative_to(side).as_posix(): p for p in found}


def seal(key: dict) -> str:
    packed = zlib.compress(json.dumps(key, ensure_ascii=False).encode("utf-8"), 9)
    return base64.b64encode(packed).decode("ascii") + "\n"


def unseal(text: str) -> dict:
    return json.loads(zlib.decompress(base64.b64decode(text)).decode("utf-8"))


def load_cases(group: str = "") -> list[Case]:
    """Every case, or those of one group ("development", "closed/group_1")."""
    found = [Case(p.parent) for p in sorted(QUESTIONS.rglob("case.json"))]
    return [c for c in found if not group or c.group == group]
