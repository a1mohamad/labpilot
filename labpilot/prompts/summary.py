"""The text summary of one side, made by map-reduce (D144, D151; M36).

The old summary read only the first 12,000 tokens of a side, so a big repository
was described by its first few files. Now the side is cut into GROUPS of whole
files of at most 12,000 tokens (a file bigger than that is cut between its
parts). One PART call per group writes a section summary, all of them at the
same time, and one FINAL call joins the sections into the summary (at most ~700
words, five fixed sections). A side that fits one group gets the final call on
its text directly: one call in all.

The section summaries are stored too (D151), but the planner does not read them
(D153: they did not help it choose files).
"""

from __future__ import annotations

from collections.abc import Sequence

from labpilot.tokens import estimate_tokens

# D110: the version of the summary instructions. A stored summary carries it in
# its key, so a new instruction is never answered from an old summary.
# 2: map-reduce over the whole side (was: one call on the first 12K tokens).
SUMMARY_VERSION = 2

SUMMARY_PART_TOKENS = 12_000  # the text of one group
# The section summaries the final call may read. A section is ~450 words (~900
# tokens), so ~25 sections fit; a bigger side's sections are each cut to an
# equal share, so every group still speaks. The "summary" route in
# llm/routes.py is sized for this number.
SUMMARY_FINAL_TOKENS = 24_000
# Flash-Lite thinks before it writes: room for the thinking and the answer.
SUMMARY_PART_MAX_TOKENS = 9_000
SUMMARY_MAX_TOKENS = 10_000

# One stored part, for grouping: (its file, its text).
SourcedText = tuple[str, str]

PART_PROMPT = """\
You are writing ONE SECTION of a reference summary of a larger work. The work \
may be code, a notebook, a paper or a standard. Other sections are written from \
other files, and a later step joins all sections into one summary, so be \
complete about THIS group and do not describe the whole work.

Read the files below. For each file, or each set of closely related files, write:
1. PURPOSE - one sentence: what it does in the work.
2. MAIN PARTS - the classes, functions, notebook sections or paper sections that \
matter, by their EXACT names.
3. BEHAVIOUR - the steps of the method or algorithm, in order: what is computed, \
by which rule or formula, when something repeats, stops or is skipped.
4. SETTINGS AND NUMBERS - every default value, hyperparameter, constant, \
threshold, size, split or reported number that could change a result, written \
as `exact_name = value`.
5. INPUTS, CHECKS AND OUTPUTS - what goes in and comes out, what is checked, \
rejected or handled as a special case.

Rules:
- Only what the text below shows. Never guess, never fill in from general knowledge.
- Copy names and values exactly as written.
- No advice, no opinion, no judgement of quality.
- Skip style, logging, printing, plotting and type hints, unless they change \
behaviour.
- Plain text. Start each file's block with its path. At most 450 words in all.

{status}

{body}

Write the section now: at most 450 words, only facts shown above."""

FINAL_PROMPT = """\
You are writing the REFERENCE SUMMARY of one whole work: code, a notebook, a \
paper or a standard. Other programs will read your summary INSTEAD of the work: \
to decide whether this work can be compared with another one, to choose which \
files to read for a question, and to write search queries. So it must be \
factual, specific and complete about what matters, and short.

{source_note}

Write these five sections, with these headings:
WHAT IT IS - two or three sentences: the kind of work (library, script, \
notebook, paper, standard), its field, its task and its data.
WHERE THINGS ARE - one short line per main folder or file: what it holds. Use \
exact paths.
HOW IT WORKS - the method or algorithm, step by step, in order.
KEY SETTINGS AND NUMBERS - the defaults, hyperparameters, constants, thresholds \
and reported numbers that most change the results, as `exact_name = value \
(where)`. At most 25.
INPUTS, CHECKS AND LIMITS - what it accepts and rejects, special cases it \
handles, what it leaves out.

Rules:
- Only facts from the text below. Never guess. Copy names and values exactly.
- If two sections of the text disagree, give both values and say where each is.
- No advice, no opinion, no judgement of quality. No style, logging or plotting \
details.
- At most 700 words in all. Shorter is fine for a small work.

{body}

Write the reference summary now: the five sections, at most 700 words."""

WHOLE_NOTE = "Below is the whole work."
SECTION_JOIN = "\n\n---\n\n"


def summary_groups(
    parts: Sequence[SourcedText], limit: int = SUMMARY_PART_TOKENS
) -> list[list[int]]:
    """The parts in groups of whole files, each group at most `limit` tokens.

    First each file becomes one unit, or several when it is bigger than `limit`
    (cut between its parts). Then the units are packed in order into groups. A
    single part bigger than `limit` is still a group of its own: it is never cut.
    """
    units: list[list[int]] = []
    size = 0
    for index, (source, text) in enumerate(parts):
        cost = estimate_tokens(text)
        if units and parts[units[-1][-1]][0] == source and size + cost <= limit:
            units[-1].append(index)
            size += cost
        else:
            units.append([index])
            size = cost
    groups: list[list[int]] = []
    size = 0
    for unit in units:
        cost = sum(estimate_tokens(parts[i][1]) for i in unit)
        if groups and size + cost <= limit:
            groups[-1] += unit
            size += cost
        else:
            groups.append(list(unit))
            size = cost
    return groups


def file_block(parts: Sequence[SourcedText]) -> str:
    """The parts of one group, with a `=== FILE path ===` line where a file starts."""
    out: list[str] = []
    last = None
    for source, text in parts:
        if source != last:
            out.append(f"=== FILE {source} ===")
            last = source
        out.append(text)
    return "\n".join(out)


def build_part_prompt(number: int, count: int, block: str) -> str:
    """The prompt of group `number` (from 1) of `count`."""
    if not block.strip():
        raise ValueError("a section summary needs some text")
    status = f"This is group {number} of {count} of the work."
    return PART_PROMPT.format(status=status, body=block)


def _first_lines(text: str, budget: int) -> str:
    if estimate_tokens(text) <= budget:
        return text
    kept: list[str] = []
    used = 0
    for line in text.split("\n"):
        cost = estimate_tokens(line + "\n")
        if used + cost > budget:
            break
        kept.append(line)
        used += cost
    return "\n".join([*kept, "(the rest of this section is cut)"])


def build_final_prompt(
    sections: Sequence[str], failed: int = 0, *, budget: int = SUMMARY_FINAL_TOKENS
) -> str:
    """The prompt that joins the section summaries; `failed` groups gave none.

    When the sections cost more than `budget` tokens, each one is cut to an equal
    share, so the last groups of a big side are not dropped.
    """
    written = [s.strip() for s in sections if s.strip()]
    if not written:
        raise ValueError("a summary needs at least one section")
    if sum(estimate_tokens(s) for s in written) > budget:
        share = max(1, budget // len(written))
        written = [_first_lines(s, share) for s in written]
    note = (
        f"Below are {len(written)} section summaries of the work, written from "
        "groups of its files"
    )
    if failed:
        note += (
            f"; {failed} groups FAILED and are missing - say that part of the "
            "work was not read"
        )
    body = SECTION_JOIN.join(written)
    return FINAL_PROMPT.format(source_note=note + ".", body=body)


def build_whole_prompt(block: str) -> str:
    """The prompt for a side that fits one group: the final call on its text."""
    if not block.strip():
        raise ValueError("a summary needs some text")
    return FINAL_PROMPT.format(source_note=WHOLE_NOTE, body=block)
