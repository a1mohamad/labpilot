from dataclasses import dataclass

from labpilot.agent._saved_value import with_tuples

OPEN = "open"
SUPPORTED = "supported"
REJECTED = "rejected"
GUESS_STATUSES = (OPEN, SUPPORTED, REJECTED)


@dataclass(frozen=True, slots=True)
class Guess:
    """One possible answer to the question ("the replay buffer is too small").

    `why` is the reason of its status, and `findings` are the numbers of the
    findings that support it. A guess is never an answer by itself: only a
    supported one, with findings, reaches the person.
    """

    text: str
    status: str = OPEN
    why: str = ""
    findings: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        with_tuples(self)
