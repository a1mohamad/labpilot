"""Decision models: they write no text, they give a probability for each answer of a
fixed list. One small client for every provider, and their own list. They are never in
CHAIN and in no chat route.

`models_for` and `limits` say who does which job (jobs.py), and `decide_with` asks: it
walks the models and their keys, and it knows the free limits (allowance.py). `decide`
is one call to one model, for the weekly check and for a measurement.
"""

from labpilot.llm.decisions.allowance import InMemory, Ledger, use_ledger
from labpilot.llm.decisions.client import (
    Answer,
    DecisionModel,
    choice,
    decide,
    on_key,
    score,
    yes_no,
)
from labpilot.llm.decisions.jobs import limits, models_for
from labpilot.llm.decisions.models import DECISION_MODELS, working
from labpilot.llm.decisions.walk import Decided, decide_with

__all__ = [
    "DECISION_MODELS",
    "Answer",
    "Decided",
    "DecisionModel",
    "InMemory",
    "Ledger",
    "choice",
    "decide",
    "decide_with",
    "limits",
    "models_for",
    "on_key",
    "score",
    "use_ledger",
    "working",
    "yes_no",
]
