import re
from bisect import bisect_left
from collections.abc import Sequence

from labpilot._text import one_form

_SPACES = re.compile(r"\s+")
_MARKS = re.compile(r"[\\$*]")


def _plain(text: str) -> str:
    # A model does not copy letter by letter. It may leave out the backslash of an
    # escaped table pipe, the dollar signs of a formula or the stars of bold text,
    # and it writes one space where the source has a line break. None of these is
    # a wrong quote, so both sides are cleaned in the same way before they meet.
    text = one_form(text)
    return _SPACES.sub(" ", _MARKS.sub("", text)).strip().casefold()


# What goes on with a number: a digit, ".9", "_000", "e-3".
_NUMBER_GOES_ON = re.compile(r"[._]?\d|e[+-]?\d")
_ENDS_IN_A_NUMBER = re.compile(r"\d\.?$")


def has_quote(part: str, quote: str) -> bool:
    """Does the quote stand in the part? A number that is cut in the middle is another
    number: "gamma = 0.9" does not stand in "gamma = 0.99" (2026-12-25)."""
    wanted, held = _plain(quote), _plain(part)
    at = held.find(wanted) if wanted else -1
    while at >= 0:
        if not _cuts_a_number(held, at, at + len(wanted)):
            return True
        at = held.find(wanted, at + 1)
    return False


def _cuts_a_number(text: str, start: int, end: int) -> bool:
    inside = text[start:end]
    if _ENDS_IN_A_NUMBER.search(inside) and _NUMBER_GOES_ON.match(text, end):
        return True
    return inside[0].isdigit() and bool(re.search(r"\d[._]?$", text[:start][-2:]))


def quoted_lines(lines: Sequence[str], quote: str) -> tuple[int, int] | None:
    """The first and the last of these lines that hold the quote, counted from 0. A
    sentence of a paper runs over several lines, and a model writes it as one."""
    if not has_quote("\n".join(lines), quote):
        return None
    ends, starts = range(1, len(lines) + 1), range(len(lines))
    # The more lines, the more surely the quote is in them: so each search halves.
    last = bisect_left(ends, True, key=lambda n: has_quote("\n".join(lines[:n]), quote))
    held = lines[: last + 1]
    after = bisect_left(starts, True, key=lambda n: not _from(held, n, quote))
    return after - 1, last


def _from(lines: Sequence[str], start: int, quote: str) -> bool:
    return has_quote("\n".join(lines[start:]), quote)


# A piece of a quote shorter than this is too short to place it safely.
MIN_PIECE_CHARS = 9


def quote_forms(quote: str) -> tuple[str, ...]:
    """The quote, then its first real piece: a model joins two lines with "..."
    (measured: 15 of 19 such quotes were placed again by their first piece)."""
    pieces = [
        piece.strip()
        for piece in quote.replace("...", "\n").splitlines()
        if len(piece.strip()) >= MIN_PIECE_CHARS
    ]
    return tuple(dict.fromkeys([quote, *pieces[:1]]))
