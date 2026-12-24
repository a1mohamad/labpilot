"""The REPORTED NUMBERS of a work: the lines that name a metric and a value (D199).

"Why is B worse?" may ask about a thing that is not so. These lines show it before
anybody explains a problem that does not exist. Code only: it finds the lines, it does
not judge them and it calculates nothing.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from labpilot.ingest import CELL_MARK, OUTPUT_SEPARATOR

LINES_SHOWN = 14
LINE_CHARS = 180
# A longer line keeps this much of its start, the name of the epoch or the run.
HEAD_CHARS = 28
CUT = "..."

_METRIC = re.compile(
    r"(?i)(?<![a-z])(?:accuracy|acc|f1|f-?score|auc|roc|precision|recall|loss|bleu|rouge"
    r"|perplexity|rmse|mse|mae|r2|error rate|map|ndcg|mrr|iou|dice|return|reward|score"
    r"|epoch \d+)(?![a-z])"
)
# A number that looks like a result: a decimal, a percent, or a value after "=" or ":".
_VALUE = re.compile(r"(?<![\w.])\d+\.\d+|(?<![\w.])\d+(?:\.\d+)?\s*%|[:=|]\s*\d{2,}\b")
# A value on data that the model did not learn from.
_HELD_OUT = re.compile(r"(?i)(?<![a-z])(?:val|valid|validation|test|eval|dev)(?![a-z])")
# A line that a framework logs about itself: "2026-01-22 01:06:38.034208: W ...".
_FRAMEWORK = re.compile(r"^\s*\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d+: [IWEF] ")
# Code that only sets or computes something reports nothing.
_CODE = re.compile(
    r"^\s*(?:def|class|if|for|while|return|import|from|self\.|[\w.\[\]]+\s*=[^=])"
)


@dataclass(frozen=True, slots=True)
class Reported:
    source: str
    line: int
    text: str


def reported_numbers(files: Mapping[str, str]) -> tuple[Reported, ...]:
    """The lines that report a number, at most LINES_SHOWN of them.

    `files` are the full texts, with the outputs of a notebook. In code only comments,
    docstrings and printed outputs count, so a default value is not a result. A long
    log keeps its first and its last lines: the last epochs matter most.

    A log with values of a validation or a test shows only those lines: the numbers of
    the training were reported as the result of a notebook (2026-12-25).
    """
    found: dict[tuple[str, str], Reported] = {}
    training: set[tuple[str, str]] = set()
    for source, text in files.items():
        prose = source.lower().endswith((".md", ".txt", ".rst", ".pdf", ".docx"))
        in_output = in_doc = False
        for number, line in enumerate(text.split("\n"), start=1):
            if CELL_MARK.match(line):
                in_output = False
            elif line.strip() == OUTPUT_SEPARATOR:
                in_output = True
            quotes = line.count('"""') + line.count("'''")
            said = prose or in_output or in_doc or quotes or line.lstrip()[:1] == "#"
            if quotes % 2:
                in_doc = not in_doc
            if not said or (_CODE.match(line) and not in_output):
                continue
            if _METRIC.search(line) and _VALUE.search(line):
                said_line = _short(line)
                # A line that a log repeats is one report.
                key = (source, said_line)
                found.setdefault(key, Reported(source, number, said_line))
                if in_output and not _HELD_OUT.search(line):
                    training.add(key)
    held_out = {key[0] for key in found if _HELD_OUT.search(key[1])}
    unique = [
        one
        for key, one in found.items()
        if key not in training or key[0] not in held_out
    ]
    if len(unique) <= LINES_SHOWN:
        return tuple(unique)
    head = LINES_SHOWN // 2
    return (*unique[:head], *unique[head - LINES_SHOWN :])


def _short(line: str) -> str:
    """One line, cut only between words: a value cut in the middle ("val_auc: 0.9") was
    read as the result (2026-12-25). The end of a long line is kept: a log writes the
    values of the validation last."""
    words = line.split()
    text = " ".join(words)
    if len(text) <= LINE_CHARS:
        return text
    head, tail = [], []
    room = LINE_CHARS - len(CUT) - 2
    while words and len(" ".join([*tail, words[-1]])) <= room - HEAD_CHARS:
        tail.insert(0, words.pop())
    while words and len(" ".join([*head, words[0]])) <= HEAD_CHARS:
        head.append(words.pop(0))
    return " ".join([*head, CUT, *tail])


def tells_nothing(line: str) -> bool:
    """A line between two results that only costs room: an empty one, a message of the
    framework, or the numbers of a step that is still running."""
    return (
        not line.strip()
        or bool(_FRAMEWORK.match(line))
        or bool(_METRIC.search(line) and _VALUE.search(line))
    )
