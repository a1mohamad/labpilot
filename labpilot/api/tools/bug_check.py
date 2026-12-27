"""BUG CHECK: some pieces of B read alone, then a strict judge (D173, D199)."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import replace
from functools import partial
from itertools import cycle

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
    same,
    suspects_schema,
    verdicts_schema,
    without_repeats,
    without_same,
)
from labpilot.api.tool_calls import ask_tool, at_once
from labpilot.api.tools.screen_suspects import misread
from labpilot.api.tools.showing import not_read, part_of, within
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import (
    BUG_CHECK_MAX_TOKENS,
    BUG_CHECK_VERSION,
    BUG_READINGS,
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
# How many suspects one judge call holds: it works an example for each. With 18 at once
# both judges ran out of time, and all 18 were lost (2026-12-25).
JUDGED_AT_ONCE = 6


def joined(lists: Sequence[Sequence[Finding]]) -> list[Finding]:
    """The suspects of all readers, each one once."""
    return without_same(one for found in lists for one in found)


def named_twice(lists: Sequence[Sequence[Finding]]) -> list[Finding]:
    """What more than one reader named, each in its own reading."""
    return [
        one
        for one in joined(lists)
        if sum(any(same(one, other) for other in found) for found in lists) > 1
    ]


class BugCheckTool:
    name = BUG_CHECK

    def __init__(
        self, readers: Sequence[LLMClient], judges: Sequence[LLMClient]
    ) -> None:
        """`readers` read the same code at the same time, each one with an instruction
        of its own (BUG_READINGS, in turn), and their lists are joined.
        `judges`: each of them judges every suspect once, at the same time (D92)."""
        self._readers = tuple(readers)
        self._judges = tuple(judges)

    def run(self, action: Action, case: Case) -> Look:
        work = case.works.get("B")
        # A alone is the reference that the person trusts: never checked (D106).
        if work is None:
            return Look("bug_check: there is no work of the person to check")
        places = work.places_for(action)
        if not places:
            line = f"bug_check: a place was not found: {action.line}"
            return Look(line, failed=True)
        whole = work.is_whole(places) and work.tokens <= CHECK_TOKENS
        shown, left = places, ()
        if not whole:
            shown, left = within(case.works, places, CHECK_TOKENS)
        if not shown:
            line = "bug_check: the pieces are too big to read; name a function"
            return Look(line, failed=True)
        look = self._check(case, work, shown, whole)
        return replace(look, line=look.line + not_read(left))

    def _check(
        self, case: Case, work: Work, places: Sequence[Place], whole: bool
    ) -> Look:
        summary = case.summaries.get("B", "")
        names = ", ".join(place.label for place in places[:5])
        parts = [part_of(work, place, links=not whole) for place in places]
        prompts = [
            build_bug_check_prompt(
                case.question, parts, reading, whole=whole, summary=summary
            )
            for reading in BUG_READINGS
        ]
        jobs = list(zip(self._readers, cycle(prompts), strict=False))
        read = partial(
            ask_tool,
            tool=LIST_SUSPECTS,
            max_tokens=BUG_CHECK_MAX_TOKENS,
            read=partial(read_suspects, work=work, pieces=places, found_by="bug check"),
            errors=(BugsError,),
        )
        answers = at_once(lambda job: read(*job), jobs)
        lists = [found for found in answers if found is not None]
        if not lists:
            return Look(f"bug check of {names}: no model answered", failed=True)
        suspects = joined(lists)
        if not suspects:
            return Look(f"checked {names} for bugs: nothing wrong was found")
        suspects = self._screened(case, work, places, suspects, named_twice(lists))
        if not suspects:
            return Look(f"checked {names} for bugs: no suspect was right")
        kept, lost = self._judged(case, work, places, suspects)
        if lost == len(suspects):
            # Never show a suspect as a bug (D199).
            line = f"bug check of {names}: {lost} suspect(s), no judge answered"
            return Look(line, failed=True)
        line = (
            f"checked {names} for bugs: {len(suspects)} suspect(s), {len(kept)} "
            "confirmed by the judge"
        )
        if lost:
            line += f", {lost} without a judge (NOT checked)"
        logger.info("bug check v%d: %s", BUG_CHECK_VERSION, line)
        return Look(line, findings=tuple(kept), failed=bool(lost))

    def _judged(
        self,
        case: Case,
        work: Work,
        places: Sequence[Place],
        suspects: Sequence[Finding],
    ) -> tuple[list[Finding], int]:
        """The suspects that survive the judges, and how many got no judge at all."""
        groups = [
            suspects[start : start + JUDGED_AT_ONCE]
            for start in range(0, len(suspects), JUDGED_AT_ONCE)
        ]
        prompts = [self._judge_prompt(case, work, places, group) for group in groups]
        jobs = [(n, judge) for n in range(len(groups)) for judge in self._judges]
        votes = at_once(
            lambda job: _vote(job[1], prompts[job[0]], groups[job[0]]), jobs
        )
        kept: list[Finding] = []
        lost = 0
        for n, group in enumerate(groups):
            # A judge that gave no answer stays in the list as None: with one voice
            # missing nothing is "proven".
            mine = votes[n * len(self._judges) : (n + 1) * len(self._judges)]
            if not any(mine):
                lost += len(group)
                continue
            for place, suspect in enumerate(group):
                its_votes = [vote.get(place) if vote else None for vote in mine]
                if not any(its_votes):
                    lost += 1  # every judge skipped this one
                    continue
                one = judged(suspect, its_votes)
                if one is not None:
                    kept.append(one)
        return kept, lost

    def _screened(
        self,
        case: Case,
        work: Work,
        places: Sequence[Place],
        suspects: Sequence[Finding],
        sure: Sequence[Finding] = (),
    ) -> list[Finding]:
        """The suspects without the ones that surely misread the code. A suspect whose
        code had no room is kept: nobody can say "no" about lines that are not shown.
        So is one that two readers named (`sure`): one small model threw a real bug out
        that both had put first, and no judge ever saw it (2026-12-27)."""
        read = self._read_by_judges(case, work, places, suspects)
        seen = [
            suspect
            for suspect in suspects
            if suspect not in sure
            and all(any(r.covers(p) for r in read) for p in suspect.places)
        ]
        if not seen:
            return list(suspects)
        out = misread(
            case.question,
            [part_of(work, place) for place in read],
            [_suspect_line(suspect) for suspect in seen],
        )
        wrong = [seen[n] for n in out]
        for suspect in wrong:
            logger.info("thrown out before the judges: %.160s", suspect.what)
        return [suspect for suspect in suspects if suspect not in wrong]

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
        around = tuple(place for one in suspects for place in one.places)
        fits = sum(work.cost(place) for place in places) <= JUDGE_TOKENS
        wanted = (*(places if fits else around), *work.behind(around))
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
            case.question,
            [
                part_of(work, place)
                for place in self._read_by_judges(case, work, places, suspects)
            ],
            [_suspect_line(suspect) for suspect in suspects],
            summary=case.summaries.get("B", ""),
        )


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
    return f"{suspect.what} It changes: {suspect.how or '?'} (`{proof.quote}`, {where})"
