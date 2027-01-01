"""THE SECOND LOOK: a strong model of another family reads the best code once.

It names far more than the quick reader (4 to 22 suspects against 0 to 5), but it needs
68 to 83 seconds (18 answers, 2026-12-31). In Quick the first look waits for it. With a
loop it reads in the background: the loop goes on, and takes its report when it comes.
"""

from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
from functools import partial

from labpilot.agent import (
    BEST_TOKENS,
    BUGS,
    BugsError,
    Case,
    DifferencesError,
    Place,
    Report,
    State,
    StillReading,
    fits_whole,
    read_differences,
    read_suspects,
)
from labpilot.api.start_facts import StartFacts
from labpilot.api.tool_calls import ask_tool
from labpilot.api.tools.bug_check import LIST_SUSPECTS
from labpilot.api.tools.compare import LIST_DIFFERENCES
from labpilot.api.tools.showing import part_of, within
from labpilot.ingest import Side
from labpilot.llm import LLMClient
from labpilot.prompts import (
    BUG_CHECK_MAX_TOKENS,
    COMPARE_MAX_TOKENS,
    build_bug_check_prompt,
    build_compare_prompt,
    readings_for,
)
from labpilot.timing import in_this_context

FOUND_BY = "second look"


class SecondLook:
    def __init__(
        self, comparing: LLMClient | None, hunting: LLMClient, facts: StartFacts
    ) -> None:
        """`comparing` and `hunting`: the strong readers of the two checks."""
        self._comparing = comparing
        self._hunting = hunting
        self._facts = facts
        self._running: Future[Report | None] | None = None

    def start(self, state: State, case: Case) -> None:
        if self._running is None:
            pool = ThreadPoolExecutor(1, thread_name_prefix="second-look")
            self._running = pool.submit(in_this_context(self.look), state, case)
            pool.shutdown(wait=False)

    def report(self, seconds: float) -> Report | None:
        try:
            return self._running.result(timeout=seconds)
        except TimeoutError:
            raise StillReading from None

    def look(self, state: State, case: Case) -> Report | None:
        """What it found, or None when no strong model answered in time."""
        shown = _best_code(state, case)
        read = tuple(place for held in shown.values() for place in held)
        if len(case.works) == 2 and case.wants != BUGS:
            found = self._differences(case, shown)
        else:
            found = self._suspects(case, shown)
        return None if found is None else Report(findings=tuple(found), read=read)

    def _differences(self, case: Case, shown: dict[Side, tuple[Place, ...]]):
        if self._comparing is None:
            return None
        whole = fits_whole(case.works)
        a, b = (
            [part_of(case.works[side], p, links=not whole) for p in shown[side]]
            for side in ("A", "B")
        )
        places = (*shown["A"], *shown["B"])
        return ask_tool(
            self._comparing,
            build_compare_prompt(
                case.brief,
                a,
                b,
                readings_for(case.works["A"].is_text)[-1],
                whole=whole,
                found_by_code=self._facts.for_compare(case.works, places),
            ),
            tool=LIST_DIFFERENCES,
            max_tokens=COMPARE_MAX_TOKENS,
            read=partial(
                read_differences, works=case.works, pieces=shown, found_by=FOUND_BY
            ),
            errors=(DifferencesError,),
        )

    def _suspects(self, case: Case, shown: dict[Side, tuple[Place, ...]]):
        work, places = case.works["B"], shown["B"]
        whole = fits_whole({"B": work})
        return ask_tool(
            self._hunting,
            build_bug_check_prompt(
                case.brief,
                [part_of(work, place, links=not whole) for place in places],
                whole=whole,
                summary=case.summaries.get("B", ""),
            ),
            tool=LIST_SUSPECTS,
            max_tokens=BUG_CHECK_MAX_TOKENS,
            read=partial(read_suspects, work=work, pieces=places, found_by=FOUND_BY),
            errors=(BugsError,),
        )


def _best_code(state: State, case: Case) -> dict[Side, tuple[Place, ...]]:
    """All of a small work, else the best functions. More code makes a strong model
    slower, and it named 17 of 18 facts with this much (M131)."""
    shown = {}
    for side, work in case.works.items():
        if fits_whole(case.works) or work.tokens <= BEST_TOKENS:
            shown[side] = work.whole()
            continue
        best = [place for place in state["reach"] if place.side == side]
        shown[side] = within(case.works, best, BEST_TOKENS)[0] or tuple(best[:1])
    return shown
