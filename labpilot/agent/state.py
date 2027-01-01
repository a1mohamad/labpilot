import operator
from typing import Annotated, Any, TypedDict

from labpilot.agent.claim import Claim
from labpilot.agent.correspondence import Correspondence
from labpilot.agent.need import Need
from labpilot.agent.notes import Notes
from labpilot.agent.place import Place


class State(TypedDict):
    """What one chat keeps (D177). It never holds code: the notes hold places, and the
    prompt and the parts of an answer stay outside (api/answering.py)."""

    # The question: the clear one, the person's own words, an offer to ask, a reply.
    question: str
    asked: str
    ask: str
    user_reply: str
    # quick, normal or deep (mode.py); a chat of before the modes has none.
    mode: str
    # The files.
    a: str
    b: str
    summary_a: str
    summary_b: str
    claims: tuple[Claim, ...]
    correspondence: Correspondence | None
    # The investigation of this question.
    need: Need
    notes: Notes
    fits: bool
    copied: bool
    read_all: bool
    # Of a very big work: the best functions that the answer reads, the best one first.
    wider: tuple[Place, ...]
    # The loop (think.py): the code that must be read before it may end, the turns so
    # far, how many rounds in a row brought nothing new, and how much was known then.
    reach: tuple[Place, ...]
    turn: int
    quiet: int
    known: tuple[int, int]
    # The answer and the chat.
    result: Any
    history: Annotated[list[str], operator.add]
    last_answer: str
    # The works that the notes are about (see works_of).
    notes_of: str


def works_of(state: State) -> str:
    """The works of this message as one text. A changed file has another id."""
    return f"{state.get('a', '')}+{state.get('b', '')}"
