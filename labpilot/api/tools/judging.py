"""THE JUDGES of suspects: is it really so, and is it wrong (D199)?

The bug check of the first look and the readers of the loop use them. Only what they
confirm is shown as a bug.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial

from labpilot.agent import (
    FALSE,
    VERDICTS_TOOL_NAME,
    BugsError,
    Case,
    Finding,
    Place,
    Vote,
    Work,
    judged,
    read_verdicts,
    verdicts_schema,
    without_repeats,
)
from labpilot.api.tool_calls import ask_tool, at_once
from labpilot.api.tools.showing import part_of, within
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import JUDGE_BUGS_MAX_TOKENS, build_judge_bugs_prompt

JUDGE_SUSPECTS = Tool(
    name=VERDICTS_TOOL_NAME,
    description="Give one verdict for each suspect.",
    parameters=verdicts_schema(),
)
# The judge reads the whole work when it is at most this big, else the pieces around
# the suspects.
JUDGE_TOKENS = 16_000
# How many suspects one judge call holds: it works an example for each. With 18 at once
# both judges ran out of time, and all 18 were lost (2026-12-25).
JUDGED_AT_ONCE = 6


class Judges:
    def __init__(self, judges: Sequence[LLMClient]) -> None:
        """Each of them judges every suspect once, at the same time (D92)."""
        self._judges = tuple(judges)

    def judged(
        self,
        case: Case,
        work: Work,
        places: Sequence[Place],
        suspects: Sequence[Finding],
    ) -> tuple[list[Finding], int]:
        """The suspects that survive the judges, and how many got no judge at all.

        The first judge is the quick one. The others, whose account takes one call at a
        time, only read what it did not call false: that one word is enough to drop a
        suspect. "On purpose" is an opinion, so there another judge is asked too."""
        first, *others = self._judges
        votes = [[vote] for vote in self._votes(first, case, work, places, suspects)]
        open_ = [n for n, (vote,) in enumerate(votes) if not (vote and _ends(vote))]
        for judge in others:
            asked = [suspects[n] for n in open_]
            for n, vote in zip(
                open_, self._votes(judge, case, work, places, asked), strict=True
            ):
                votes[n].append(vote)
        kept: list[Finding] = []
        lost = 0
        for suspect, given in zip(suspects, votes, strict=True):
            if not any(given):
                lost += 1
                continue
            # A judge that gave no answer stands in the list as None: with one voice
            # missing nothing is "proven".
            one = judged(suspect, given)
            if one is not None:
                kept.append(one)
        return kept, lost

    def _votes(
        self,
        judge: LLMClient,
        case: Case,
        work: Work,
        places: Sequence[Place],
        suspects: Sequence[Finding],
    ) -> list[Vote | None]:
        """One vote of this judge for each suspect, None where it gave none."""
        starts = range(0, len(suspects), JUDGED_AT_ONCE)
        groups = [suspects[n : n + JUDGED_AT_ONCE] for n in starts]
        answers = at_once(
            lambda group: _vote(
                judge, self._judge_prompt(case, work, places, group), group
            ),
            groups,
        )
        return [
            (answer or {}).get(place)
            for group, answer in zip(groups, answers, strict=True)
            for place in range(len(group))
        ]

    def _read_by_judges(
        self,
        case: Case,
        work: Work,
        places: Sequence[Place],
        suspects: Sequence[Finding],
    ) -> tuple[Place, ...]:
        """The judge reads more than the finder did: also the functions that the
        suspicious code uses. "This placeholder is never filled" was judged as real
        three times, because the function that fills it was only a name (2026-12-25).
        """
        # What B "does not do" is shown by a line of A: then only the read code of B
        # can say if it is so.
        around = tuple(p for one in suspects for p in one.places if p.side == work.side)
        fits = sum(work.cost(place) for place in places) <= JUDGE_TOKENS
        wanted = (*(places if fits or not around else around), *work.behind(around))
        read, _ = within(case.works, without_repeats(wanted), JUDGE_TOKENS)
        return read

    def _judge_prompt(
        self,
        case: Case,
        work: Work,
        places: Sequence[Place],
        suspects: Sequence[Finding],
    ) -> str:
        return build_judge_bugs_prompt(
            case.brief,
            [
                part_of(work, place)
                for place in self._read_by_judges(case, work, places, suspects)
            ],
            [_suspect_line(suspect) for suspect in suspects],
            summary=case.summaries.get("B", ""),
        )


def _ends(vote: Vote) -> bool:
    """Does this vote decide alone? See `judged` in agent/bug_check_schema.py."""
    return vote[0] == FALSE


def _vote(judge: LLMClient, prompt: str, suspects: Sequence[Finding]):
    """The verdicts of one judge about one group, or None when no model answered."""
    return ask_tool(
        judge,
        prompt,
        tool=JUDGE_SUSPECTS,
        max_tokens=JUDGE_BUGS_MAX_TOKENS,
        read=partial(read_verdicts, count=len(suspects)),
        errors=(BugsError,),
    )


def _suspect_line(suspect: Finding) -> str:
    proof = suspect.proofs[0]
    where = proof.place.name or proof.place.source
    if suspect.missing:
        where = f"a line of the reference, {where}"
    return f"{suspect.what} It changes: {suspect.how or '?'} (`{proof.quote}`, {where})"
