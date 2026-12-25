"""Decision models: they write no text, they give a probability for each answer of a
fixed list. One small client for every provider, and their own list. They are never in
CHAIN and in no chat route.

`decide_with` is the door for the app: it walks the models and their keys. `decide` is
one call to one model, for the weekly check and for a measurement.
"""

from labpilot.llm.decisions.client import (
    Answer,
    DecisionModel,
    choice,
    decide,
    on_key,
    score,
    yes_no,
)
from labpilot.llm.decisions.models import DECISION_MODELS, working
from labpilot.llm.decisions.walk import Decided, decide_with

__all__ = [
    "DECISION_MODELS",
    "Answer",
    "Decided",
    "DecisionModel",
    "choice",
    "decide",
    "decide_with",
    "on_key",
    "score",
    "working",
    "yes_no",
]
