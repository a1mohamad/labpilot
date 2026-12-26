"""Step 6, the answer: from the notes and the real code of their places (D180)."""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

from labpilot.agent import (
    BUGS,
    CHECK,
    DIFFER,
    EXPLAIN,
    IMPROVE,
    Case,
    Load,
    Notes,
    Place,
    State,
    case_of,
)
from labpilot.api.chains import for_task
from labpilot.api.chat_situation import chat_situations
from labpilot.api.errors import GenerationUnavailable
from labpilot.api.finding_lines import notes_text
from labpilot.api.left_out import left_out, with_left_out
from labpilot.api.start_facts import StartFacts
from labpilot.api.tools.showing import within
from labpilot.ingest import Chunk
from labpilot.llm import AllFreeTiersExhausted, LLMClient, LLMResult, routes
from labpilot.prompts import build_answer_prompt, build_chat_prompt, repaired

logger = logging.getLogger(__name__)

# The code that the answer reads, when the works are not read whole.
ANSWER_CODE_TOKENS = 14_000


@dataclass(slots=True)
class Shown:
    """What the answer of ONE question was made from. It stays outside the saved chat:
    `ask()` hands it to the page, which resolves the citations against `chunks`."""

    prompt: str = ""
    chunks: tuple[Chunk, ...] = ()
    totals: dict[str, int] | None = None


def generate(client: LLMClient, prompt: str, *, max_tokens: int) -> LLMResult:
    """The text of one model, or the API's own error when every tier failed."""
    try:
        return client.generate(prompt, max_tokens=max_tokens)
    except AllFreeTiersExhausted as exc:
        raise GenerationUnavailable(
            "every free tier failed", attempts=exc.attempts
        ) from exc


def answer_task(sides: Sequence[str], wants: str) -> str:
    """The route of the answer: a chat, a short one, or the report on a cause."""
    if not sides:
        return "respond_chat"
    if len(sides) == 1 or wants in (CHECK, EXPLAIN):
        return "respond_one"
    return "respond_two"


def answer_places(case: Case, notes: Notes) -> tuple[Place, ...]:
    """The places the answer reads: those of the findings that matter first, then what
    is still open, the newest first."""
    behind = [place for _, finding in notes.ordered for place in finding.places]
    opened = list(reversed(notes.open))
    mine = [p for p in dict.fromkeys((*behind, *opened)) if p.side in case.works]
    return within(case.works, mine, ANSWER_CODE_TOKENS)[0]


def make_answerer(
    client: LLMClient, load: Load, facts: StartFacts, shown: Shown
) -> Callable[[State], LLMResult]:
    def answer(state: State) -> LLMResult:
        need, last_answer = state["need"], state.get("last_answer", "")
        if not need.files:
            history = state.get("history", ())
            found = chat_situations(
                state["question"],
                history,
                last_answer,
                files_open=bool(state.get("a") or state.get("b")),
            )
            shown.prompt = build_chat_prompt(
                state["question"], last_answer, history, found
            )
        else:
            shown.prompt = _with_files(state, last_answer)
        task = answer_task(need.sides if need.files else (), need.wants)
        result = generate(
            for_task(client, task),
            shown.prompt,
            max_tokens=routes.TASKS[task].max_tokens,
        )
        text = repaired(result.text, shown.chunks)
        if need.files and need.wants in (DIFFER, BUGS, IMPROVE):
            missing = left_out(state["question"], text, state.get("notes") or Notes())
            text = with_left_out(text, missing, shown.chunks)
        return replace(result, text=text)

    def _with_files(state: State, last_answer: str) -> str:
        case, need = case_of(state, load), state["need"]
        notes = state.get("notes") or Notes()
        whole = bool(state.get("read_all"))
        works = case.works.values()
        places = [p for work in works for p in work.whole()]
        if not whole:
            places = list(answer_places(case, notes))
        shown.chunks = tuple(c for work in works for c in work.parts_at(places))
        shown.totals = {side: w.part_count for side, w in case.works.items()}
        return build_answer_prompt(
            case.question,
            sides=need.sides,
            wants=need.wants,
            everything=need.everything,
            notes=notes_text(notes),
            facts=facts.for_answer(case, notes),
            chunks=shown.chunks,
            whole=whole,
            last_answer=last_answer if state.get("history") else "",
        )

    return answer
