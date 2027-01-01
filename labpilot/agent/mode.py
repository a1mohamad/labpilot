"""The three MODES: one graph, and only these numbers differ.

Quick looks once. Normal and Deep also FOLLOW: the loop works on jobs until nothing is
open, and a second reader checks what it found (prove.py). Deep reads more, plans more,
and goes on after a round that brought nothing new.
The numbers are first guesses. A mode is the most that a question may use.
"""

from dataclasses import dataclass

from labpilot.clock import ANSWER_SECONDS, QUESTION_SECONDS

QUICK, NORMAL, DEEP = "quick", "normal", "deep"


@dataclass(frozen=True, slots=True)
class Mode:
    """`rounds`: how often the investigator may plan new jobs, 0 = no loop. `jobs`: how
    many in one round. `must_read`: so many tokens of the best code of each side must be
    read before the end. `statements`: how many sentences of a paper are checked one by
    one. `quiet`: after so many rounds without anything new the loop ends. `seconds`:
    for the whole question."""

    name: str
    rounds: int
    jobs: int
    must_read: int
    statements: int
    quiet: int
    seconds: float


MODES: dict[str, Mode] = {
    mode.name: mode
    for mode in (
        Mode(QUICK, 0, 0, 0, 0, 0, QUESTION_SECONDS),
        Mode(NORMAL, 3, 4, 30_000, 8, 1, 330.0 + ANSWER_SECONDS),
        Mode(DEEP, 6, 5, 60_000, 24, 2, 540.0 + ANSWER_SECONDS),
    )
}
MOST_ROUNDS = max(mode.rounds for mode in MODES.values())


def mode_named(name: str | None) -> Mode:
    """A chat that was saved before there were modes has none: that is Normal."""
    return MODES[name or NORMAL]
