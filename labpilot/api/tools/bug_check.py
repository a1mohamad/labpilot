"""BUG CHECK: some pieces of B read alone, then a strict judge (D173, D199)."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import replace
from functools import partial

from labpilot.agent import (
    BUG_CHECK,
    SUSPECTS_TOOL_NAME,
    VERDICTS_TOOL_NAME,
    Action,
    BugsError,
    Case,
    Finding,
    Look,
    Place,
    Work,
    judged,
    read_suspects,
    read_verdicts,
    suspects_schema,
    verdicts_schema,
    without_repeats,
)
from labpilot.api.tool_calls import ask_tool, at_once
from labpilot.api.tools.showing import not_read, part_of, within
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import (
    BUG_CHECK_MAX_TOKENS,
    BUG_CHECK_VERSION,
    JUDGE_BUGS_MAX_TOKENS,
    build_bug_check_prompt,
    build_judge_bugs_prompt,
)

logger = logging.getLogger(__name__)

LIST_SUSPECTS = Tool(
    name=SUSPECTS_TOOL_NAME,
    description="List what may be wrong in the work, or an empty list.",
    parameters=suspects_schema(),
)
JUDGE_SUSPECTS = Tool(
    name=VERDICTS_TOOL_NAME,
    description="Give one verdict for each suspect.",
    parameters=verdicts_schema(),
)
# What one check reads: one call on 5,000 to 21,000 tokens found about 70% of the key
# bugs (M40).
CHECK_TOKENS = 20_000
# The judge reads the whole work when it is at most this big, else the pieces around
# the suspects.
JUDGE_TOKENS = 16_000


class BugCheckTool:
    name = BUG_CHECK

    def __init__(self, reader: LLMClient, judges: Sequence[LLMClient]) -> None:
        """`judges`: each of them judges every suspect once, at the same time (D92)."""
        self._reader = reader
        self._judges = tuple(judges)

    def run(self, action: Action, case: Case) -> Look:
        work = case.works.get("B")
        # A alone is the reference that the person trusts: never checked (D106).
        if work is None:
            return Look("bug_check: there is no work of the person to check")
        places = work.places_for(action)
        if not places:
            return Look(f"bug_check: a place was not found: {action.line}")
        whole = work.is_whole(places) and work.tokens <= CHECK_TOKENS
        shown, left = places, ()
        if not whole:
            shown, left = within(case.works, places, CHECK_TOKENS)
        if not shown:
            return Look("bug_check: the pieces are too big to read; name a function")
        look = self._check(case, work, shown, whole)
        return replace(look, line=look.line + not_read(left))

    def _check(
        self, case: Case, work: Work, places: Sequence[Place], whole: bool
    ) -> Look:
        summary = case.summaries.get("B", "")
        names = ", ".join(place.label for place in places[:5])
        parts = [part_of(work, place, links=not whole) for place in places]
        suspects = ask_tool(
            self._reader,
            build_bug_check_prompt(case.question, parts, whole=whole, summary=summary),
            tool=LIST_SUSPECTS,
            max_tokens=BUG_CHECK_MAX_TOKENS,
            read=partial(read_suspects, work=work, pieces=places, found_by="bug check"),
            errors=(BugsError,),
        )
        if suspects is None:
            return Look(f"bug check of {names}: no model answered", failed=True)
        if not suspects:
            return Look(f"checked {names} for bugs: nothing wrong was found")
        kept, answered = self._judged(case, work, places, suspects)
        if not answered:
            # Never show a suspect as a bug (D199).
            line = (
                f"bug check of {names}: {len(suspects)} suspect(s), no judge answered"
            )
            return Look(line, failed=True)
        line = (
            f"checked {names} for bugs: {len(suspects)} suspect(s), {len(kept)} "
            "confirmed by the judge"
        )
        logger.info("bug check v%d: %s", BUG_CHECK_VERSION, line)
        return Look(line, findings=tuple(kept))

    def _judged(
        self,
        case: Case,
        work: Work,
        places: Sequence[Place],
        suspects: Sequence[Finding],
    ) -> tuple[list[Finding], bool]:
        """The suspects that survive the judge, and whether any judge answered.

        The judge reads more than the finder did: also the functions that the suspicious
        code uses. "This placeholder is never filled" was judged as real three times,
        because the function that fills it was only a name (2026-12-25).
        """
        around = tuple(place for one in suspects for place in one.places)
        fits = sum(work.cost(place) for place in places) <= JUDGE_TOKENS
        wanted = (*(places if fits else around), *work.behind(around))
        read, _ = within(case.works, without_repeats(wanted), JUDGE_TOKENS)
        parts = [part_of(work, place) for place in read]
        lines = [_suspect_line(suspect) for suspect in suspects]
        prompt = build_judge_bugs_prompt(
            case.question, parts, lines, summary=case.summaries.get("B", "")
        )

        def vote(judge: LLMClient):
            return ask_tool(
                judge,
                prompt,
                tool=JUDGE_SUSPECTS,
                max_tokens=JUDGE_BUGS_MAX_TOKENS,
                read=partial(read_verdicts, count=len(suspects)),
                errors=(BugsError,),
            )

        votes = [answer for answer in at_once(vote, self._judges) if answer]
        kept = [
            one
            for n, suspect in enumerate(suspects)
            if (one := judged(suspect, [answer.get(n) for answer in votes])) is not None
        ]
        return kept, bool(votes)


def _suspect_line(suspect: Finding) -> str:
    proof = suspect.proofs[0]
    where = proof.place.name or proof.place.source
    return f"{suspect.what} It changes: {suspect.how or '?'} (`{proof.quote}`, {where})"
