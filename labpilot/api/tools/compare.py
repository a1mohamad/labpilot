"""COMPARE: some pieces of A with some pieces of B, always both ways (D173).

Two readings with different jobs run at the same time (M84), and beside them a strong
model does the second one again (D247). Every line that a model
quotes is looked up in the code, and "the other side does not do it" is searched in the
whole side, so a finding that reaches the notes has a real proof.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import replace
from functools import partial

from labpilot.agent import (
    BEST_TOKENS,
    COMPARE,
    COMPARE_TOOL_NAME,
    SIDE_TOKENS,
    Action,
    Case,
    DifferencesError,
    Finding,
    Look,
    Place,
    Works,
    compare_schema,
    fits_whole,
    read_differences,
)
from labpilot.api.tool_calls import ask_tool, at_once
from labpilot.api.tools.showing import not_read, part_of, within
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import (
    COMPARE_MAX_TOKENS,
    COMPARE_VERSION,
    Reading,
    build_compare_prompt,
    readings_for,
)

logger = logging.getLogger(__name__)

LIST_DIFFERENCES = Tool(
    name=COMPARE_TOOL_NAME,
    description="List the real differences between A and B, or an empty list.",
    parameters=compare_schema(),
)


class CompareTool:
    name = COMPARE

    def __init__(
        self,
        client: LLMClient,
        found_by_code: Callable[[Works, tuple[Place, ...]], str],
        *,
        strong: LLMClient | None = None,
        changed_copy: Callable[[Works], bool] = lambda works: False,
    ) -> None:
        """`strong` reads for the second job too. Not in a `changed_copy`: there code
        shows the changed lines, and the quick model named every fact."""
        self._client = client
        self._strong = strong
        self._changed_copy = changed_copy
        # (works, the places) -> the candidates that code found in those files.
        self._found_by_code = found_by_code

    def run(self, action: Action, case: Case) -> Look:
        works = case.works
        if len(works) < 2:
            return Look("compare: there are no two works to compare")
        places = {side: work.places_for(action) for side, work in works.items()}
        for side, found in places.items():
            if not found:
                line = f"compare: a place was not found in {side}: {action.line}"
                return Look(line, failed=True)
        # The agent may name every file of a big work: that is still not read whole.
        named_all = all(work.is_whole(places[side]) for side, work in works.items())
        whole = named_all and fits_whole(works)
        left: tuple[Place, ...] = ()
        if not whole:
            for side, named in places.items():
                places[side], too_big = within(works, named, SIDE_TOKENS)
                left += too_big
        look = self._compare(case, places, whole)
        read = () if look.failed and not look.findings else (*places["A"], *places["B"])
        return replace(look, line=look.line + not_read(left), read=read)

    def _compare(
        self, case: Case, places: dict[str, tuple[Place, ...]], whole: bool
    ) -> Look:
        a, b = places["A"], places["B"]
        if not a or not b:
            line = "compare: the pieces of one side are too big to show"
            return Look(line, failed=True)
        readings = readings_for(case.works["A"].is_text)
        jobs = [(self._client, reading, places, whole) for reading in readings]
        if self._strong is not None and not self._changed_copy(case.works):
            best = places if whole else self._best(case, places)
            # First, because of two findings with the same lines the first one stays.
            jobs.insert(0, (self._strong, readings[-1], best, whole))
        answers = at_once(partial(self._read, case), jobs)
        found = [one for answer in answers if answer is not None for one in answer]
        # A reading that one of its models did has worked.
        done = {
            reading.name
            for (_, reading, *_), answer in zip(jobs, answers, strict=True)
            if answer is not None
        }
        failed = [reading.name for reading in readings if reading.name not in done]
        names = f"{_names(a)} with {_names(b)}"
        if len(failed) == len(readings):
            return Look(f"compare {names}: no model answered", failed=True)
        line = f"compared {names}: {len(found) or 'no'} difference(s)"
        if failed:
            line += f" (the reading of the {failed[0]} did not work)"
        logger.info("compare v%d: %s", COMPARE_VERSION, line)
        return Look(line, findings=tuple(found), failed=bool(failed))

    def _best(
        self, case: Case, places: dict[str, tuple[Place, ...]]
    ) -> dict[str, tuple[Place, ...]]:
        """The first places of each side, the best ones, that a strong model reads. A
        side in one big piece is shown as it is: with none of its code a model would
        write that this side never does a thing."""
        return {
            side: within(case.works, named, BEST_TOKENS)[0] or named
            for side, named in places.items()
        }

    def _read(
        self,
        case: Case,
        job: tuple[LLMClient, Reading, dict[str, tuple[Place, ...]], bool],
    ) -> tuple[Finding, ...] | None:
        client, reading, places, whole = job
        # A whole small work needs no links: everything they point to is there.
        parts = {
            side: [part_of(case.works[side], p, links=not whole) for p in shown]
            for side, shown in places.items()
        }
        prompt = build_compare_prompt(
            case.brief,
            parts["A"],
            parts["B"],
            reading,
            whole=whole,
            found_by_code=self._found_by_code(case.works, (*places["A"], *places["B"])),
        )
        return ask_tool(
            client,
            prompt,
            tool=LIST_DIFFERENCES,
            max_tokens=COMPARE_MAX_TOKENS,
            read=partial(
                read_differences,
                works=case.works,
                pieces=places,
                found_by=f"compare: {reading.name}",
            ),
            errors=(DifferencesError,),
        )


def _names(places: tuple[Place, ...], shown: int = 5) -> str:
    names = [p.label for p in places]
    more = f" and {len(names) - shown} more" if len(names) > shown else ""
    return ", ".join(names[:shown]) + more
