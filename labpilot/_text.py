from __future__ import annotations

import unicodedata

ERROR_BODY_CHARS = 300


def truncate(text: str, limit: int = ERROR_BODY_CHARS) -> str:
    text = text.strip()
    return text if len(text) <= limit else f"{text[:limit]}…"


def storable(text: str) -> str:
    """The text without what Postgres refuses: a NUL, and half of a character pair (a
    cut emoji in a notebook, a file name in an old encoding). A real paper held 67 NULs
    and its upload failed (2026-12-26). No line goes away."""
    text = text.replace("\x00", "")
    return text.encode("utf-8", errors="replace").decode("utf-8")


def one_form(text: str) -> str:
    """The text with each letter written in ONE way, only to compare two texts.

    A file may write "ŷ" as a y and a hat, and a model copies it as one letter. They
    look the same and are not equal: 12 of 19 suspects about a Julia file were thrown
    away as "this line does not exist" (2026-12-27).
    """
    return unicodedata.normalize("NFKC", text)
