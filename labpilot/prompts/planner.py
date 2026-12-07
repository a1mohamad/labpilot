"""The planner prompt, version 7 (the study's v10; D153, D155; M44, M47).

The planner reads, for each side, the REFERENCE SUMMARY (map-reduce, D144) and
the FILE MAP (U2, made by code), and, when both sides are code, the MATCHED
SETTINGS table (made by code). It writes a "focus" first (which place of A is
compared with which place of B, and why), then the queries, each with the
"file" that holds its place. The comparison reads the files the plan names.

The old outline (corpus_map) is gone: U2 holds its line numbers.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from labpilot.tokens import estimate_tokens

# The wording below is FIXED. Change it only together with this number, and the
# number is logged beside every plan, so a plan can be tied to its wording.
# 7: the study's v10 (focus, a file per query, up to three parts on a vague
# question, follow the parent class), reading the summaries, U2 and the match
# table instead of the outline.
PLANNER_VERSION = 7

# The answer is a short plan, but a tier that thinks spends tokens first, so
# this is only a backstop. A small number would give such a tier an empty
# answer and waste it. The study (M44, M47) used the same number.
PLANNER_MAX_TOKENS = 4_000

# What the WHOLE planner prompt may cost, in the estimate the length check uses.
# The two summaries, two file maps and the match table of a big pair need more
# than Gemma's 16,000 tokens, so the "plan" route no longer starts with Gemma
# (its prompt size in llm/routes.py is this number). A bigger side's file map is
# cut to fit, never the instruction. A test ties the two numbers.
PLANNER_INPUT_LIMIT = 24_000

STEP_MEANINGS: dict[str, str] = {
    "summarize": "write a short summary of each file",
    "find_differences": "compare A and B both ways: what B does otherwise or "
    "leaves out of what A states, and what B does that A never says",
    "find_bugs": "read B alone and look for its defects: in the code, the "
    "logic, the method, the numbers and the idea itself",
}

PLANNER = """\
You are the search planner of LabPilot. LabPilot compares two works. A is the \
reference (for example a paper, a standard or the original code). B is the work \
being checked (for example the user's code). A user asks why their results differ.

You do not answer the question. You plan the search. LabPilot will search each \
side with your queries and will then read ONLY the few places that the search \
finds: about 8 places on each side. So every query must lead to a place that \
can explain the difference.

WHAT YOU GET
For each side, pieces written earlier from the WHOLE work (described just before \
them). When both sides are code, a list of MATCHED SETTINGS made by code comes \
first. After the pieces: the steps you may choose, and the user's question.

HOW TO PLAN - think in this order, and write the result in "focus"
1. Find the subject. If the question names a part (an algorithm, a model, a \
function, a section, a setting), the subject is that part on both sides. If it \
does not name one, use the pieces to find what A and B have in common: the parts \
on both sides that do the same job. When a side holds many separate parts that \
do the same kind of job (for example many algorithms, models or modules) and the \
question does not say which one, cover up to THREE parts that both sides have: \
first the parts whose files the MATCHED SETTINGS list pairs with the most \
differences, then the parts the words of the question fit best. Give each part \
its own focus line. When the question names a part, the subject is that part only.
2. Match the places. For the subject, find the place on A and the matching place \
on B. The two sides may use different names for the same thing (for example lr \
and learning_rate): use each side's own names.
2b. Follow the parents. When the FILE MAP shows that the subject's class inherits \
from a parent class (class X(Parent)), the defaults, the training or main loop \
and the checks it uses may live in the parent's file. Find that file in the FILE \
MAP and add its place to the focus when it may differ.
3. Find what may differ there. Look at BOTH kinds of difference:
   - settings: a default value, a hyperparameter, a constant, a size or a \
threshold that differs;
   - behaviour: a step that one side has and the other lacks, a different \
formula, rule, order, check, special case or option. The reference summaries \
describe how each work runs: compare them step by step.
   The MATCHED SETTINGS list shows only settings with the SAME name and a \
different value. It misses renamed settings and every difference in behaviour, \
so never stop at it.
4. Write "focus": 1 to 4 short lines, each in the form 'A: <file path> <place> \
| B: <file path> <place> | <what may differ>'.

HOW TO WRITE QUERIES
- A query is words that appear in the file itself, never a question. LabPilot \
finds the places where most of the words of a query appear.
- Aim each query at ONE place on ONE side. Put several exact names from that \
same place in one query (settings, functions, classes, variables).
- When the pieces show a value, write it in the query next to its name \
("batch_size = 32"). A value is rarer than a name: it leads to the place that \
SETS it, and not to a place that only mentions the name (a comment, a docstring, \
a log line).
- For each focus line, write at least one query on side A and one on side B, \
each with that side's own names and values.
- Give each query the "file" that holds its place: copy the path exactly as the \
FILE MAP writes it at the start of the file's line. LabPilot then searches only \
that file. Leave "file" out only when you do not know the file, or the place is \
spread over many files.
- Copy names exactly from the pieces, with the same spelling and case.
  Good query: "timeout_seconds = 30 max_retries = 5 backoff_factor = 0.5" with \
file "src/net/client.py".
  Bad query: "what timeout does it use?"
- Write 2 to {max_queries} queries. Spread them over the places of your focus; \
never two queries that look for the same place on the same side.
- The question itself is searched too, so do not copy it.

THE OTHER FIELDS
steps: what to run. Use only the steps listed below, and choose the fewest that \
answer the question. An empty list is allowed.
about: which work the question is about, A, B or both. Say A or B only when the \
question names one work, or one thing that only that work holds. A comparison, \
or a question that is not clear, is both.
files: false only when the question can be answered without reading any file \
(a general question, or thanks). When you are not sure, true.
fresh: true when the question asks whether a work does or has ONE specific \
thing, a yes or no check of one named behavior. False when it asks what the \
works say, where something is, how it works, why results differ, for a summary, \
a comparison or the bugs. When you are not sure, false.
ask: usually empty. Write one short question for the person only when they \
speak about their OWN result and do not say what it is or how it was measured. \
At most two short lines. Never repeat or reword the person's own question. When \
you are not sure, leave it empty.

{pieces}

STEPS YOU MAY CHOOSE
{steps}

THE QUESTION
{question}

Call make_plan once. Write its fields in this order: "focus" first, then \
"queries", then the rest."""

FILE_MAP_NOTE = (
    "A FILE MAP of a code side lists its folders and files with their size; each "
    "file line starts with the file's FULL path; under each file, what it defines "
    "(classes, their methods, functions with their default arguments) and its "
    "settings with values, each with its line numbers (L120-140 means lines 120 to "
    "140). A FILE MAP of a paper or a standard lists its section titles with their "
    "lines and, under each section, the claims found in it (single checkable facts)."
)
PIECES_NOTE = (
    "For each side you get two pieces written earlier from the WHOLE work: a "
    "reference summary (what the work is, where things are, how it works, its key "
    "settings with exact names and values) and a FILE MAP. "
    + FILE_MAP_NOTE
    + " Their exact names and values are good words for queries."
)
MATCH_HEADING = "=== A AND B: MATCHED SETTINGS (made by code) ==="
NONE = "(none)"


def _cut(text: str, budget: int) -> str:
    """The first lines of `text` that fit `budget` tokens, and a note of the rest."""
    if estimate_tokens(text) <= budget:
        return text
    lines = text.split("\n")
    kept: list[str] = []
    used = 0
    for line in lines:
        cost = estimate_tokens(line + "\n")
        if used + cost > budget:
            break
        kept.append(line)
        used += cost
    left = len(lines) - len(kept)
    return "\n".join([*kept, f"... (cut here to fit: {left} more lines not shown)"])


def build_planner_pieces(
    summaries: Mapping[str, str],
    united: Mapping[str, str],
    match: str = "",
    *,
    budget: int,
) -> str:
    """The pieces the planner reads, in `budget` tokens at most.

    The summaries are short and always kept. When the whole does not fit, the
    match table is cut to a quarter of the budget, and then each side's file map
    to an equal share of what is left.
    """
    sides = sorted(set(summaries) | set(united))
    head = f"{MATCH_HEADING}\n{match.strip()}\n\n" if match.strip() else ""

    def assemble(maps: Mapping[str, str], top: str) -> str:
        blocks = []
        for side in sides:
            text = summaries.get(side, "").strip() or NONE
            blocks.append(f"=== SIDE {side}: REFERENCE SUMMARY ===\n{text}")
            blocks.append(f"=== SIDE {side}: FILE MAP ===\n{maps.get(side) or NONE}")
        return top + PIECES_NOTE + "\n\n" + "\n\n".join(blocks)

    whole = assemble(united, head)
    if estimate_tokens(whole) <= budget:
        return whole
    if head:
        head = _cut(head, budget // 4)
    fixed = estimate_tokens(assemble(dict.fromkeys(sides, ""), head))
    # Each cut map ends with a note line of about 16 tokens: kept out of its share.
    share = max(1, (budget - fixed) // max(1, len(sides)) - 20)
    cut = {side: _cut(united.get(side, ""), share) for side in sides}
    return assemble(cut, head)


def build_planner_prompt(
    question: str, pieces: str, steps: Sequence[str], *, max_queries: int
) -> str:
    for step in steps:
        if step not in STEP_MEANINGS:
            raise ValueError(f"no meaning is written for the step {step!r}")

    listed = "\n".join(f"- {step}: {STEP_MEANINGS[step]}" for step in steps)
    return PLANNER.format(
        max_queries=max_queries, pieces=pieces, steps=listed, question=question
    )


def pieces_budget(fixed_tokens: int) -> int:
    """What is left for the pieces after the instruction and the schema."""
    return max(1, PLANNER_INPUT_LIMIT - fixed_tokens)
