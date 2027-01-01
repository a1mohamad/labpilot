"""BUG CHECK: some pieces of B read alone, then a strict judge (D173, D199)."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import replace
from functools import partial

from labpilot.agent import (
    BUG_CHECK,
    SUSPECTS_TOOL_NAME,
    Action,
    BugsError,
    Case,
    Finding,
    Look,
    Place,
    Work,
    read_suspects,
    suspects_schema,
    without_same,
)
from labpilot.api.tool_calls import ask_tool, at_once
from labpilot.api.tools.judging import Judges
from labpilot.api.tools.showing import not_read, part_of, within
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import (
    BUG_CHECK_MAX_TOKENS,
    BUG_CHECK_VERSION,
    build_bug_check_prompt,
)

logger = logging.getLogger(__name__)

LIST_SUSPECTS = Tool(
    name=SUSPECTS_TOOL_NAME,
    description="List what may be wrong in the work, or an empty list.",
    parameters=suspects_schema(),
)
# What one check reads: one call on 5,000 to 21,000 tokens found about 70% of the key
# bugs (M40).
CHECK_TOKENS = 20_000


def joined(lists: Sequence[Sequence[Finding]]) -> list[Finding]:
    """The suspects of all readers, each one once."""
    return without_same(one for found in lists for one in found)


class BugCheckTool:
    name = BUG_CHECK

    def __init__(
        self, readers: Sequence[LLMClient], judges: Sequence[LLMClient]
    ) -> None:
        """`readers` read the same code at the same time, and their lists are joined.
        `judges`: each of them judges every suspect once, at the same time (D92)."""
        self._readers = tuple(readers)
        self._judges = Judges(judges)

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
        read = () if look.failed and not look.findings else tuple(shown)
        return replace(look, line=look.line + not_read(left), read=read)

    def _check(
        self, case: Case, work: Work, places: Sequence[Place], whole: bool
    ) -> Look:
        summary = case.summaries.get("B", "")
        names = ", ".join(place.label for place in places[:5])
        parts = [part_of(work, place, links=not whole) for place in places]
        read = partial(
            ask_tool,
            prompt=build_bug_check_prompt(
                case.brief, parts, whole=whole, summary=summary
            ),
            tool=LIST_SUSPECTS,
            max_tokens=BUG_CHECK_MAX_TOKENS,
            read=partial(read_suspects, work=work, pieces=places, found_by="bug check"),
            errors=(BugsError,),
        )
        lists = [found for found in at_once(read, self._readers) if found is not None]
        if not lists:
            return Look(f"bug check of {names}: no model answered", failed=True)
        suspects = joined(lists)
        if not suspects:
            return Look(f"checked {names} for bugs: nothing wrong was found")
        kept, lost = self._judges.judged(case, work, places, suspects)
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
