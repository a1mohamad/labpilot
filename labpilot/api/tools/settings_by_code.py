"""Settings that CODE found to be different become findings (M106).

Two readings by a model look for differences, and they pass over some that stand in a
long list of options: epochs 90 and 300 were in the table of settings and in no finding.
So after the readings code takes its own table. A decision model says for each setting
if a finding names it already, what kind it is, and if it matters for the question. The
values and the lines are copied by code, so nothing here can be made up. When no model
was free for the readings, these findings are still there.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from labpilot.agent import (
    CHANGES,
    DIFFERENCE,
    MAY_CHANGE,
    PROBABLE,
    PROVEN,
    Case,
    Finding,
    Place,
    Proof,
    Work,
)
from labpilot.llm import (
    AllFreeTiersExhausted,
    DecisionModel,
    choice,
    decide_with,
    yes_no,
)
from labpilot.prompts import (
    SETTING_KIND,
    SETTING_KINDS,
    SETTING_MATTERS,
    SETTING_MATTERS_NO,
    SETTING_MATTERS_YES,
    SETTING_NAMED,
    SETTING_NAMED_NO,
    SETTING_NAMED_YES,
    WORK_WORDS,
    SettingPair,
    setting_pairs,
    settings_text,
)

logger = logging.getLogger(__name__)

SETTING_MODELS = (
    DecisionModel("GOOGLE", "gemini-decision-2"),
    DecisionModel("GOOGLE", "gemini-decision-1"),
)
SETTINGS_SECONDS = 6.0
# Read by hand on the rows of 7 saved comparisons (M106).
NOT_NAMED_BELOW = 0.4
MATTERS_FROM = 0.6
CHANGES_FROM = 0.75
# The most rows of one comparison: a pair of big scripts has about 20 that differ.
MOST_ROWS = 30
# "Not set here" is no value: the real one is set somewhere else.
_NO_VALUE = frozenset({"None", "''", '""', "null", "~"})


def rows_of(case: Case, places: Sequence[Place]) -> list[SettingPair]:
    """The declared settings that differ in the files of these places, each one once."""
    a, b = (case.works.get(side) for side in "AB")
    if a is None or b is None or a.is_text or b.is_text:
        return []
    files = [
        {p.source: work.files[p.source] for p in places if p.side == work.side}
        for work in (a, b)
    ]
    rows = {
        (row.name_a, row.value_a, row.value_b): row
        for row in reversed(setting_pairs(*files))
        if row.declared and not row.equal and not {row.value_a, row.value_b} & _NO_VALUE
    }
    return list(reversed(rows.values()))[:MOST_ROWS]


def settings_by_code(
    case: Case, places: Sequence[Place], found: Sequence[Finding]
) -> tuple[Finding, ...]:
    """The settings that differ, matter for the question and stand in no finding yet."""
    rows = rows_of(case, places)
    if not rows:
        return ()
    about = " ".join(
        f"{side} is: {' '.join(case.summaries.get(side, '').split()[:WORK_WORDS])}"
        for side in "AB"
    )
    text = settings_text(case.question, about, [finding.what for finding in found])
    kinds = {name: when for name, (when, _) in SETTING_KINDS.items()}
    asked = {}
    for n, row in enumerate(rows):
        name = row.name_b
        asked[f"named{n}"] = yes_no(
            SETTING_NAMED.format(name=name), yes=SETTING_NAMED_YES, no=SETTING_NAMED_NO
        )
        asked[f"kind{n}"] = choice(SETTING_KIND.format(name=name), kinds)
        asked[f"matters{n}"] = yes_no(
            SETTING_MATTERS.format(name=name, a=row.value_a, b=row.value_b),
            yes=SETTING_MATTERS_YES,
            no=SETTING_MATTERS_NO,
        )
    try:
        got = decide_with(
            SETTING_MODELS, text, asked, total_seconds=SETTINGS_SECONDS
        ).answers
    except AllFreeTiersExhausted:
        return ()
    made = []
    for n, row in enumerate(rows):
        matters = got[f"matters{n}"].value
        _, how = SETTING_KINDS[got[f"kind{n}"].value]
        if got[f"named{n}"].value < NOT_NAMED_BELOW and how and matters >= MATTERS_FROM:
            effect = CHANGES if matters >= CHANGES_FROM else MAY_CHANGE
            made.append(_finding(case, row, how, effect))
    logger.info(
        "settings by code: %d of %d rows are new findings", len(made), len(rows)
    )
    return tuple(made)


def _finding(case: Case, row: SettingPair, how: str, effect: str) -> Finding:
    a, b = case.works["A"], case.works["B"]
    return Finding(
        DIFFERENCE,
        f"The setting {row.name_b} differs: A has {row.value_a}, B has {row.value_b}",
        effect,
        how,
        a=_proof(a, row.file_a, row.line_a),
        b=_proof(b, row.file_b, row.line_b),
        sure=PROVEN if row.one_level else PROBABLE,
        found_by="the table of settings",
    )


def _proof(work: Work, source: str, line: int) -> Proof:
    quote = work.files[source].split("\n")[line - 1].strip()
    return Proof(work.around(source, line, line), quote)
