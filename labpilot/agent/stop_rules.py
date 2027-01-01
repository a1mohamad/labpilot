"""When the loop ends (D179, docs page 45). CODE decides it and writes why.

There is no word "done" for the model, and an empty list of jobs is one too. Before, one
finding of the first check or the word of a weak reader ended the loop: it took a turn
in 24 of 272 saved runs.
"""

from labpilot.agent.mode import Mode

# A turn of the investigator takes about 15 seconds (M97) and the readings after it
# about 25. With less time before the answer must begin, their result could not be used.
TURN_SECONDS = 20.0
READING_SECONDS = 30.0
# The second reader needs about 12 to 18 seconds, a second try as much again. It has a
# share of its own: a loop that ended by the time left it too little.
PROVING_SECONDS = 35.0

NOTHING_OPEN = "nothing is open: no job waits, and the chosen code was read"
NOTHING_NEW = "the last round brought nothing new"
ROUND_LIMIT = "the last round of this mode"
TIME_LIMIT = "the time of this mode was over"
MODEL_FAILED = "no model answered a turn of the investigator"


def seconds_for_the_loop(before_the_answer: float) -> float:
    """What is left for turns and readings (`before_the_answer`: clock.py)."""
    return before_the_answer - PROVING_SECONDS


def no_time_for_a_turn(left: float) -> bool:
    """`left`: the seconds that the loop still has."""
    return left < TURN_SECONDS


def no_time_for_a_reading(left: float) -> bool:
    return left < READING_SECONDS


def no_time_for_a_job(left: float) -> bool:
    """A turn may still say what explains the question, but a job that it plans could
    not be read any more."""
    return left < TURN_SECONDS + READING_SECONDS


def may_not_end(mode: Mode, turn: int, quiet: int) -> bool:
    """May the investigator NOT leave its list of jobs empty? In the first round nobody
    has followed anything yet: one finding of the first look ended the very first run of
    this loop before a single reading (2026-12-31). A mode that waits for more than one
    quiet round goes on until a round has brought nothing new."""
    return turn == 1 or (mode.quiet > 1 and quiet == 0)


def is_quiet(mode: Mode, quiet: int, *, unread: bool) -> bool:
    """So many rounds in a row brought nothing new that more of them make no sense. Not
    while a part of the chosen code was read by nobody: the end may not hide it."""
    return quiet >= mode.quiet and not unread
