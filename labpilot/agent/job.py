"""The unit of work of an investigation: a JOB (docs page 45).

A job follows ONE thing through the work. It is an order to look, never a question: any
answer closes a question (42 of 42 points were "answered" on 2026-12-28), and nobody
sees what was not looked at.
"""

from dataclasses import dataclass, replace

from labpilot.agent._saved_value import with_tuples
from labpilot.agent.finding import Proof
from labpilot.agent.place import Place

# Who made it.
PLANNED = "planned"
STATEMENTS = "statements of A"
NOT_READ = "code that nobody has read"
BY_CODE = "the way through the work"
SECOND_LOOK = "a second look by another model"

OPEN = "open"
# A model works on it in the background, and the loop does not wait for it.
RUNNING = "running"
DONE = "done"
NOT_CHECKED = "not checked"

# A reader may go on with the code that it asked for: this many readings at most.
READINGS = 3
# A silent model is asked once more.
SILENT = 2


@dataclass(frozen=True, slots=True)
class Fine:
    """A step that was followed and is right, with the line that shows it."""

    step: str
    proof: Proof


@dataclass(frozen=True, slots=True)
class Job:
    """`places`: where to begin. `asked`: the code that its reader asked for, the newest
    last, and `told`: what the tools said about it. `readings`: how often a reader
    worked on it; `silent`: how often no model answered. `result`: one line for the
    notebook."""

    title: str
    text: str
    places: tuple[Place, ...] = ()
    made_by: str = PLANNED
    status: str = OPEN
    asked: tuple[Place, ...] = ()
    told: tuple[str, ...] = ()
    readings: int = 0
    silent: int = 0
    result: str = ""

    def __post_init__(self) -> None:
        with_tuples(self)

    @property
    def is_open(self) -> bool:
        return self.status == OPEN

    def after_silence(self) -> "Job":
        """No model answered. The job stays open for one more try, and is never told as
        "nothing found"."""
        silent = self.silent + 1
        # The strong model of the second look had its time; nobody asks it twice.
        again = silent < SILENT and self.made_by != SECOND_LOOK
        status = OPEN if again else NOT_CHECKED
        return replace(self, silent=silent, status=status, result="no model answered")

    def after_reading(
        self, result: str, asked: tuple[Place, ...], told: tuple[str, ...]
    ) -> "Job":
        """CODE closes a job, never a word of the reader: it is done when nothing that
        the reader asked for came back, or when it has had its readings."""
        readings = self.readings + 1
        goes_on = bool(asked or told) and readings < READINGS
        return replace(
            self,
            status=OPEN if goes_on else DONE,
            asked=(*self.asked, *asked),
            told=(*self.told, *told),
            readings=readings,
            result="; ".join(filter(None, (self.result, result))),
        )
