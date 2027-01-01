"""The model calls of the agent: its first choice of places, and each of its turns."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from functools import partial

from labpilot.agent import (
    ACTIONS_A_TURN,
    BUG_CHECK,
    CHOOSE_TOOL_NAME,
    COMPARE,
    MAX_TURNS,
    TURN_TOOL_NAME,
    Case,
    Choice,
    Choose,
    Notes,
    Place,
    State,
    TakeTurn,
    Turn,
    TurnError,
    choose_schema,
    read_choice,
    read_turn,
    turn_schema,
    without_repeats,
)
from labpilot.api.finding_lines import notes_text
from labpilot.api.pieces import QuestionPieces
from labpilot.api.start_facts import StartFacts
from labpilot.api.tool_calls import ask_tool
from labpilot.api.tools.showing import part_of, within
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import (
    CHOOSE_MAX_TOKENS,
    CHOOSE_PIECES_TOKENS,
    TURN_MAX_TOKENS,
    WANTS,
    build_choose_prompt,
    build_turn_prompt,
)

logger = logging.getLogger(__name__)

# The code that one turn reads (D174, a guess). The newest places come first: they are
# what the agent just asked for.
OPEN_TOKENS = 12_000


def make_chooser(client: LLMClient, pieces: QuestionPieces) -> Choose:
    def choose(state: State, case: Case) -> Choice:
        sides = tuple(case.works)
        prompt = build_choose_prompt(
            case.question,
            WANTS[case.wants],
            pieces.text(state, sides, budget=CHOOSE_PIECES_TOKENS),
            sides=sides,
        )
        made = ask_tool(
            client,
            prompt,
            tool=Tool(
                name=CHOOSE_TOOL_NAME,
                description="Choose where to look first.",
                parameters=choose_schema(sides),
            ),
            max_tokens=CHOOSE_MAX_TOKENS,
            read=partial(read_choice, works=case.works),
            errors=(TurnError,),
        )
        if made is None:
            raise TurnError("no tier could choose places")
        logger.info("choice: A %s, B %s, search %s", made.a, made.b, made.searches)
        return made

    return choose


def open_places(case: Case, notes: Notes) -> dict[str, tuple[Place, ...]]:
    """The places whose code this turn reads, by side: what the agent asked for, then
    the others, each time the newest that fit (D263)."""
    asked = without_repeats(tuple(reversed(notes.asked)))
    rest = [p for p in reversed(notes.open) if not any(a.covers(p) for a in asked)]
    mine = [place for place in (*asked, *rest) if place.side in case.works]
    fits, _ = within(case.works, mine, OPEN_TOKENS)
    shown = without_repeats(fits)  # a function is not shown twice when its file fits
    return {side: tuple(p for p in shown if p.side == side) for side in case.works}


def allowed_tools(case: Case, tools: Sequence[str]) -> tuple[str, ...]:
    """Compare needs two works, and only the person's own work is checked for bugs."""
    blocked = set()
    if len(case.works) < 2:
        blocked.add(COMPARE)
    if "B" not in case.works:
        blocked.add(BUG_CHECK)
    return tuple(name for name in tools if name not in blocked)


def make_turn_taker(
    client: LLMClient, facts: StartFacts, tools: Sequence[str]
) -> TakeTurn:
    def take_turn(state: State, case: Case) -> Turn:
        notes = state["notes"]
        allowed = allowed_tools(case, tools)
        shown = open_places(case, notes)
        parts = {
            side: [part_of(case.works[side], place) for place in places]
            for side, places in shown.items()
        }
        prompt = build_turn_prompt(
            case.question,
            WANTS[case.wants],
            sides=tuple(case.works),
            start=facts.for_turns(case, notes),
            notes=notes_text(notes),
            a=parts.get("A", ()),
            b=parts.get("B", ()),
            tools=allowed,
            turn=state["turn"] + 1,
            turns=MAX_TURNS,
            actions=ACTIONS_A_TURN,
        )
        made = ask_tool(
            client,
            prompt,
            tool=Tool(
                name=TURN_TOOL_NAME,
                description="Settle the guesses, then choose actions or stop.",
                parameters=turn_schema(allowed),
            ),
            max_tokens=TURN_MAX_TOKENS,
            read=partial(
                read_turn,
                works=case.works,
                pieces=shown,
                findings=len(notes.findings),
                limit=ACTIONS_A_TURN,
            ),
            errors=(TurnError,),
        )
        if made is None:
            raise TurnError("no tier could take a turn")
        return made

    return take_turn
