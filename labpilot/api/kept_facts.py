"""Did a new wording of a question keep what the person said? Code can see a part of
it: the numbers, the names, the links and the pieces of code (V55).

It cannot see a changed meaning in plain words. When it is not sure, the person's own
words are used, and nothing is lost.
"""

from __future__ import annotations

import re
from collections import Counter

_CODE = re.compile(r"```.*?```|`[^`\n]+`", re.DOTALL)
_MARK = re.compile(r"\[CODE \d+\]")
_LINK = re.compile(r"https?://[^\s)>\]]+")
_NUMBER = re.compile(r"(?<![\w.])\d[\d_,]*(?:\.\d+)?(?:e[-+]?\d+)?", re.IGNORECASE)
# A word that only code or a product can have: my_model.py, nn.Linear, ResNet50, f1.
_NAME = re.compile(
    r"\b(?:[A-Za-z_]\w*(?:[./\\:-]\w+)+|\w*_\w+|[A-Za-z]+\d\w*|\w*[a-z][A-Z]\w*)\b"
)
_WORD = re.compile(r"[^\W\d_]+")
# A text that grew more than this got something that the person did not say. Some words
# always have room, and more of them in a chat: "And for a CNN?" becomes a question.
MOST_LONGER = 2.4
FREE_WORDS = 12
FREE_WORDS_IN_A_CHAT = 20
# The share of the person's own words (the first letters of each, so a corrected ending
# counts) that must stand in the new text. A question of a few words that points into
# the chat ("what about second one") has nothing to keep.
KEPT_WORDS = 0.6
FEW_WORDS = 5
STEM = 4


def without_code(text: str) -> tuple[str, list[str]]:
    """The text with a mark for each piece of code, and the pieces."""
    pieces: list[str] = []

    def mark(found: re.Match) -> str:
        pieces.append(found.group(0))
        return f"[CODE {len(pieces)}]"

    return _CODE.sub(mark, text), pieces


def with_code(text: str, pieces: list[str]) -> str:
    for number, piece in enumerate(pieces, start=1):
        text = text.replace(f"[CODE {number}]", piece)
    return text


def _numbers(text: str) -> set[str]:
    """10,000 and 10000 are one number, and so are 0.50 and 0.5."""
    plain = (x.replace(",", "").replace("_", "") for x in _NUMBER.findall(text))
    return {f"{float(x):g}" for x in plain}


def _squeezed(text: str) -> str:
    """Only letters and digits: "multi class" and "Multi-class" are one word."""
    return re.sub(r"[\W_]+", "", text.lower())


def _missing(pattern: re.Pattern, of: str, inside: str) -> list[str]:
    where = _squeezed(inside)
    return [x for x in pattern.findall(of) if _squeezed(x) not in where]


def _stems(text: str) -> Counter:
    return Counter(w.lower()[:STEM] for w in _WORD.findall(text) if len(w) > 2)


def what_changed(old: str, new: str, chat: str = "") -> str | None:
    """What the new wording lost or made up, or None. `chat`: a name or a number from
    there may come in, because "it" gets its name."""
    if sorted(_MARK.findall(old)) != sorted(_MARK.findall(new)):
        return "a piece of code is lost"
    if lost := _numbers(old) - _numbers(new):
        return f"a number is lost: {', '.join(sorted(lost))}"
    if made_up := _numbers(new) - _numbers(old) - _numbers(chat):
        return f"a number is new: {', '.join(sorted(made_up))}"
    for what, pattern in (("a link", _LINK), ("a name", _NAME)):
        if lost := _missing(pattern, old, new):
            return f"{what} is lost: {', '.join(lost)}"
        if made_up := _missing(pattern, new, f"{old} {chat}"):
            return f"{what} is new: {', '.join(made_up)}"
    words_old, words_new = len(old.split()), len(new.split())
    free = FREE_WORDS_IN_A_CHAT if chat.strip() else FREE_WORDS
    if words_new > max(MOST_LONGER * words_old, words_old + free):
        return f"it grew from {words_old} to {words_new} words"
    mine = _stems(old)
    kept = sum((mine & _stems(new)).values())
    points_back = chat.strip() and words_old <= FEW_WORDS
    if mine and not points_back and kept < KEPT_WORDS * sum(mine.values()):
        return f"only {kept} of {sum(mine.values())} words are the person's own"
    return None
