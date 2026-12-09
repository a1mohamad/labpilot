"""Is a side code or text (a paper, a standard, a report)? Decided by tokens (D166).

A real repository is never ALL code: it has a README, a changelog, docs. So
"every file is code" called every real repository a paper. Measured 2026-12-09
on ten whole repositories read as a git upload reads them: code was 73% to 98%
of the tokens, and every one had text files; every paper side was 0% code (M53). So
the side is text when its text files hold MORE tokens than its code files.
"""

from __future__ import annotations

from collections.abc import Iterable

from labpilot.file_kinds import is_program
from labpilot.tokens import estimate_tokens

# A side is text when text holds more than this share of its tokens.
TEXT_SIDE_SHARE = 0.5


def text_share(pieces: Iterable[tuple[str, str]]) -> float:
    """The share of the tokens in text files; pieces are (file, text)."""
    text = code = 0
    for source, body in pieces:
        tokens = estimate_tokens(body)
        if is_program(source):
            code += tokens
        else:
            text += tokens
    total = text + code
    return text / total if total else 0.0


def is_text_side(pieces: Iterable[tuple[str, str]]) -> bool:
    """True when the side is a paper, a standard or a report, not code."""
    return text_share(pieces) > TEXT_SIDE_SHARE
