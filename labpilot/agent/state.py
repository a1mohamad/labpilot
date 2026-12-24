import operator
from typing import Annotated, Any, TypedDict

from labpilot.agent.action import Action
from labpilot.agent.claim import Claim
from labpilot.agent.correspondence import Correspondence
from labpilot.agent.need import Need
from labpilot.agent.notes import Notes


class State(TypedDict):
    """What one chat keeps (D177). It never holds code: the notes hold places, and the
    prompt and the parts of an answer stay outside (api/answering.py)."""

    # The question: the clear one, the person's own words, an offer to ask, a reply.
    question: str
    asked: str
    ask: str
    user_reply: str
    fast: bool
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
    started: float
    turn: int
    actions: tuple[Action, ...]
    # The answer and the chat.
    result: Any
    history: Annotated[list[str], operator.add]
    last_answer: str
