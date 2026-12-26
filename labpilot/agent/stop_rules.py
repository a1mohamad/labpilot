"""When the loop ends (D179). The agent says it is done; code checks the rules.

The numbers are first guesses: SHERLOC allows 20 turns and uses about 5.
"""

from labpilot.agent.notes import Notes

MAX_TURNS = 8
# A turn takes about 15 seconds (M97) and a check that it starts about 20 or more. With
# less time than this before the answer must begin, the result of a turn could not be
# used any more, so none begins: three of 22 questions paid for such a turn (M101).
TURN_SECONDS = 20.0
ACTIONS_SECONDS = 25.0
# A turn starts at most this many actions; they run at the same time.
ACTIONS_A_TURN = 3

DONE = "the agent was done"
NO_ACTIONS = "nothing new to look at"
TURN_LIMIT = "the turn limit"
TIME_LIMIT = "the time limit"
MODEL_FAILED = "no model answered a turn"


def no_time_for_a_turn(left: float) -> bool:
    """`left`: the seconds before the answer must begin (clock.py)."""
    return left < TURN_SECONDS


def why_stop(notes: Notes, *, turn: int, left: float, done: bool, actions: int) -> str:
    """The reason to stop after this turn, or "" to go on. `left`: the seconds before
    the answer must begin.

    The agent may only be "done" when the first round has run: a free loop on a weak
    model looked at the file names and stopped (M41).
    """
    if turn >= MAX_TURNS:
        return TURN_LIMIT
    if done and notes.checked:
        return DONE
    if not actions:
        return NO_ACTIONS
    if left < ACTIONS_SECONDS:
        return TIME_LIMIT
    return ""
