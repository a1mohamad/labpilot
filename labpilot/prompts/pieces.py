"""What a step reads to KNOW a work before it reads code: the summaries, the file maps
and what code found in both sides (D171, D174).

The rewrite of the question and the agent's first turn read the same pieces. The maps
are the big part, so they are cut to a budget; a summary never is.
"""

from __future__ import annotations

from collections.abc import Mapping

from labpilot.tokens import estimate_tokens

NONE = "(none)"
SIDE_NAME = {
    "A": "A (the REFERENCE: a paper, a standard or code the user trusts)",
    "B": "B (the USER'S OWN WORK, the one being checked)",
}

WORK_GUIDE = """\
HOW TO READ THE WORK SECTION
- SUMMARY: a short description of one side, written earlier from the WHOLE side: what it
  is, where things are, how it works, its key settings with exact names and values.
- FILE MAP: every file of a code side with its size; under each file, what it defines
  (classes, functions with their default arguments) and its settings with values. For a
  paper or a standard, the FILE MAP lists its section titles and, under each, the claims
  found there (single checkable facts).
- MATCHED SETTINGS (only when both sides are code): settings with the same or a similar
  name on both sides and another value, found by code.
- ONLY ON ONE SIDE (only when both sides are code): names that one side has and the
  other does not, found by code. A renamed thing can look like this.
These sections are FACTS about the work. Never use a name that is not there."""


def cut(text: str, budget: int) -> str:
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


def work_pieces(
    summaries: Mapping[str, str],
    maps: Mapping[str, str],
    together: str = "",
    *,
    budget: int,
) -> str:
    """The WORK section, in about `budget` tokens at most.

    When the whole does not fit, `together` (what code found in both sides) is cut to
    a quarter of the budget, and each file map to an equal share of what is left.
    """
    sides = sorted(set(summaries) | set(maps))

    def assemble(shown: Mapping[str, str], both: str) -> str:
        blocks = []
        for side in sides:
            summary = summaries.get(side, "").strip() or NONE
            blocks.append(f"##### SIDE {SIDE_NAME[side]}")
            blocks.append(f"=== SIDE {side} / SUMMARY ===\n{summary}")
            file_map = shown.get(side, "").strip() or NONE
            blocks.append(f"=== SIDE {side} / FILE MAP ===\n{file_map}")
        if both.strip():
            blocks.append(f"##### A AND B TOGETHER (found by code)\n{both.strip()}")
        return "\n\n".join(blocks)

    whole = assemble(maps, together)
    if estimate_tokens(whole) <= budget:
        return whole
    both = cut(together, budget // 4)
    fixed = estimate_tokens(assemble(dict.fromkeys(sides, ""), both))
    # Each cut map ends with a note line of about 16 tokens: kept out of its share.
    share = max(1, (budget - fixed) // max(1, len(sides)) - 20)
    return assemble({side: cut(maps.get(side, ""), share) for side in sides}, both)
