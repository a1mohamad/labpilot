"""When the loop ends (D179). The agent says it is done; code checks the rules.

The numbers are first guesses: SHERLOC allows 20 turns and uses about 5.
"""

from labpilot.agent.notes import Notes

MAX_TURNS = 8
# Seconds from the start of the question after which no new turn begins, so the
# answer is still written in time.
LOOP_SECONDS = 150.0
# A turn starts at most this many actions; they run at the same time.
ACTIONS_A_TURN = 3

DONE = "the agent was done"
NO_ACTIONS = "nothing new to look at"
TURN_LIMIT = "the turn limit"
TIME_LIMIT = "the time limit"
MODEL_FAILED = "no model answered a turn"


def why_stop(
    notes: Notes, *, turn: int, seconds: float, done: bool, actions: int
) -> str:
    """The reason to stop after this turn, or "" to go on.

    The agent may only be "done" when the first round has run: a free loop on a weak
    model looked at the file names and stopped (M41).
    """
    if turn >= MAX_TURNS:
        return TURN_LIMIT
    if seconds >= LOOP_SECONDS:
        return TIME_LIMIT
    if done and notes.checked:
        return DONE
    if not actions:
        return NO_ACTIONS
    return ""
