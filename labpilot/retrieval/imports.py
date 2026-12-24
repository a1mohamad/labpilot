"""Which file of a work an import of Python points to."""

from __future__ import annotations

from collections.abc import Collection


def resolve(
    source: str, module: str | None, level: int, sources: Collection[str]
) -> str | None:
    """The stored file an import points to, or None (a library, not this side).

    `from .base import X` in `pkg/train.py` points to `pkg/base.py` or to
    `pkg/base/__init__.py`. An absolute import (`from pkg.base import X`) may
    match a file at any depth, because an upload often starts one folder up.
    """
    parts = module.split(".") if module else []
    if level:
        folder = source.split("/")[:-1]
        folder = folder[: len(folder) - (level - 1)] if level > 1 else folder
        wanted = "/".join(folder + parts)
    else:
        wanted = "/".join(parts)
    if not wanted:
        return None
    for candidate in sources:
        for ending in (f"{wanted}.py", f"{wanted}/__init__.py"):
            if candidate == ending or candidate.endswith("/" + ending):
                return candidate
    return None
