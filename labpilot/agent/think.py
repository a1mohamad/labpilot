import logging
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from labpilot.agent.action import BUG_CHECK, Action
from labpilot.agent.cases import Load, case_of
from labpilot.agent.errors import TurnError
from labpilot.agent.need import Need
from labpilot.agent.notes import Notes
from labpilot.agent.state import State
from labpilot.agent.stop_rules import (
    MODEL_FAILED,
    TIME_LIMIT,
    no_time_for_a_turn,
    why_stop,
)
from labpilot.agent.tools import Case
from labpilot.agent.turn_schema import Turn
from labpilot.clock import seconds_for_checks

logger = logging.getLogger(__name__)

TakeTurn = Callable[[State, Case], Turn]


def new_actions(turn: Turn, notes: Notes, need: Need) -> tuple[Action, ...]:
    """The actions that may run: never one that ran before (D179), and never a bug
    check of the reference (D106)."""
    return tuple(
        action
        for action in turn.actions
        if action.key not in notes.done
        and not (action.tool == BUG_CHECK and "B" not in need.sides)
    )


def make_think_node(
    load: Load, take_turn: TakeTurn
) -> Callable[[State], dict[str, Any]]:
    """One turn of the agent: it reads the notes and the open code, settles its
    guesses, and chooses the next actions or stops."""

    def think_node(state: State) -> dict[str, Any]:
        notes, number = state["notes"], state["turn"] + 1
        if no_time_for_a_turn(seconds_for_checks()):
            logger.info("turn %d: not begun, the time is over", number)
            return {"notes": replace(notes, stopped=TIME_LIMIT), "actions": ()}
        try:
            turn = take_turn(state, case_of(state, load))
        except TurnError as exc:
            # A model that fails in the middle ends the loop, not the answer.
            logger.warning("turn %d failed, the answer goes on: %s", number, exc)
            stopped = replace(notes, stopped=MODEL_FAILED)
            return {"notes": stopped, "turn": number, "actions": ()}
        actions = new_actions(turn, notes, state["need"])
        notes = notes.with_guesses(turn.guesses).with_findings(turn.seen)
        reason = why_stop(
            notes,
            turn=number,
            left=seconds_for_checks(),
            done=turn.done,
            actions=len(actions),
        )
        logger.info(
            "turn %d: %s; next: %s%s",
            number,
            [f"{g.status}: {g.text}" for g in notes.guesses],
            [action.line for action in actions],
            f"; stop: {reason}" if reason else "",
        )
        return {
            "notes": replace(notes, stopped=reason),
            "turn": number,
            "actions": () if reason else actions,
        }

    return think_node
