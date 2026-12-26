from __future__ import annotations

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
