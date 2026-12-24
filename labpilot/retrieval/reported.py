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

_METRIC = re.compile(
    r"(?i)(?<![a-z])(?:accuracy|acc|f1|f-?score|auc|roc|precision|recall|loss|bleu|rouge"
    r"|perplexity|rmse|mse|mae|r2|error rate|map|ndcg|mrr|iou|dice|return|reward|score"
    r"|epoch \d+)(?![a-z])"
)
# A number that looks like a result: a decimal, a percent, or a value after "=" or ":".
_VALUE = re.compile(r"(?<![\w.])\d+\.\d+|(?<![\w.])\d+(?:\.\d+)?\s*%|[:=|]\s*\d{2,}\b")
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
    """
    found: dict[tuple[str, str], Reported] = {}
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
                said_line = " ".join(line.split())[:LINE_CHARS]
                # A line that a log repeats is one report.
                key = (source, said_line)
                found.setdefault(key, Reported(source, number, said_line))
    unique = list(found.values())
    if len(unique) <= LINES_SHOWN:
        return tuple(unique)
    head = LINES_SHOWN // 2
    return (*unique[:head], *unique[head - LINES_SHOWN :])
