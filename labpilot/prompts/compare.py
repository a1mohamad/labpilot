"""The comparison prompt, answer v2 (D155; M46, M47).

One call reads what the planner chose on each side (the named files WHOLE, and
+S: the definitions they use from other files) and lists the differences. Two
changes made v2 better than v1 (66/68 items against 52/55, M46): it works FILE
PAIR BY FILE PAIR and writes every difference, and it CHECKS a list of
candidates made by code (the match table and the one-side lists).

The answer is plain lines, one difference per line:
    <what> | A: <what A does, file> | B: <what B does, file>
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from labpilot.tokens import estimate_tokens

# The wording below is FIXED: change it only together with this number. It is
# in the key of the saved differences.
COMPARE_VERSION = 1

# A thinking tier spends tokens before it writes 40 lines (the study: 12,000;
# 14,000 here, a number no other step asks for, so a test fake can tell it apart).
COMPARE_MAX_TOKENS = 14_000

# What one side may send. The study (M47) read ~20K tokens a pair with no cap;
# these caps only stop a huge file (a notebook with its data) from filling the
# prompt. A named file that does not fit is left out, and the prompt says so.
COMPARE_FILE_TOKENS = 20_000  # the named files of one side, whole
CANDIDATES_TOKENS = 4_000  # the candidate list (match table + one-side lists)

LINE_SEPARATOR = " | "

COMPARE = """\
You compare two works. A is the reference. B is the work being checked. The \
user asks: {question}

Below is the code that was chosen for this question from each side (whole \
files, and some definitions they use), and a list of CANDIDATES made by code.

HOW TO WORK
1. Go file by file. For each file of B, find the file of A that does the same \
job. Compare the two part by part: first the settings and default values, then \
each function or step in order (what is computed, by which formula, when \
something repeats, stops or is skipped, what is checked), then what one side \
has and the other lacks.
2. Check every CANDIDATE: read the code of both sides and keep it only when it \
is a real difference (a renamed setting with the same value is not a difference).
3. Write EVERY difference you find that could change the result. Two works of \
this size often differ in 10 to 30 places; do not stop at the first few.

Rules: only what the code below shows; never guess; one line per difference, \
in the form "<what> | A: <what A does, file> | B: <what B does, file>". At most \
40 lines, the most important first.

=== CANDIDATES (made by code; check each one) ===
{candidates}

=== CODE OF A ===
{a}

=== CODE OF B ===
{b}

Write the list now."""

NOTHING = "(nothing chosen)"
NO_CANDIDATES = "(none)"

# A slice of a file: (source, first line, last line), as retrieval.Slice gives it.
LineRange = tuple[str, int, int]


def _lines(text: str, start: int, end: int) -> str:
    return "\n".join(text.split("\n")[start - 1 : end])


def reading_text(
    files: Mapping[str, str],
    named: Sequence[str],
    slices: Sequence[LineRange] = (),
    *,
    limit: int = COMPARE_FILE_TOKENS,
) -> tuple[str, tuple[str, ...]]:
    """What one side sends: its named files whole, then its slices.

    Returns the text and the named files that did not fit `limit` (they are
    named in the text too, so the model knows they were not read).
    """
    blocks: list[str] = []
    left_out: list[str] = []
    used = 0
    for source in named:
        if source not in files:
            continue
        block = f"--- file {source} ---\n{files[source]}"
        cost = estimate_tokens(block)
        if used + cost > limit:
            left_out.append(source)
            continue
        blocks.append(block)
        used += cost
    for source, start, end in slices:
        if source in files:
            text = _lines(files[source], start, end)
            blocks.append(f"--- from {source}, lines {start}-{end} ---\n{text}")
    if left_out:
        listed = ", ".join(left_out)
        blocks.append(f"(too big to send, not read: {listed})")
    return ("\n\n".join(blocks) or NOTHING), tuple(left_out)


def _cut(text: str, budget: int) -> str:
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
    return "\n".join([*kept, "... (more candidates not shown)"])


def build_compare_prompt(
    question: str, a_text: str, b_text: str, candidates: str
) -> str:
    if not question.strip():
        raise ValueError("a comparison needs the question")
    listed = _cut(candidates.strip(), CANDIDATES_TOKENS) or NO_CANDIDATES
    return COMPARE.format(
        question=question.strip(),
        candidates=listed,
        a=a_text.strip() or NOTHING,
        b=b_text.strip() or NOTHING,
    )


def compare_lines(answer: str) -> list[tuple[str, str, str]]:
    """The answer's difference lines as (what, A's side, B's side).

    A line counts when it has at least two `|` separators, so a heading, a
    blank line or a sentence is skipped. List marks and numbers in front are
    removed, and so are the `A:` and `B:` labels. A markdown table works too:
    its outer bars are removed, and its heading and rule rows are skipped.
    """
    found: list[tuple[str, str, str]] = []
    for raw in answer.split("\n"):
        line = raw.strip().strip("`").strip().strip("|").strip()
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 3:
            continue
        what = parts[0].lstrip("-*0123456789.): ").strip().strip('"*').strip()
        a_side = LINE_SEPARATOR.join(parts[1:-1])
        b_side = parts[-1]
        if a_side.upper() in ("A", "") and b_side.upper() in ("B", ""):
            continue  # a table heading such as "what | A | B"
        a_side = a_side[2:].strip() if a_side[:2].upper() == "A:" else a_side
        b_side = b_side[2:].strip() if b_side[:2].upper() == "B:" else b_side
        if what and (a_side or b_side):
            found.append((what, a_side, b_side))
    return found
