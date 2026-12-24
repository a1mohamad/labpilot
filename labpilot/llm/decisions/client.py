"""Ask a decision model some questions about one text.

    answers = decide(model, "The mug arrived broken.", {
        "damaged": yes_no("Did the item arrive damaged?"),
        "team": choice("Who should answer?", {"billing": "money", "help": "the rest"}),
    })
    answers["damaged"].value  -> 0.98  (the probability of "yes")
    answers["team"].value     -> "help"

The questions look the same at every provider; only the address, the key and the word
for the text differ ("input" at Google, "state" at the others). The guide of Google:
https://aistudio.google.com/docs/decisions. The model never sees the name of a
question, so the whole question must stand in its instructions.

A failure is an LLMError with its HTTP status, like in the chat client. An answer that
is missing, or that is not in the list we gave, is a failure too and never a guess.
"""

from __future__ import annotations

import dataclasses
import os
from collections.abc import Mapping
from dataclasses import dataclass, field

import requests

from labpilot._text import truncate
from labpilot.llm._http import error_from_response
from labpilot.llm.errors import LLMError

GOOGLE_URL = "https://generativelanguage.googleapis.com/v1beta/decisions"
CLOUDFLARE_URL = "https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/"
TIMEOUT = (10.0, 60.0)
# One session for the process: a kept connection answers in 0.1 s, a new one needs 0.6 s
# for its handshake (measured 2026-12-25), and a question asks two or three times.
_SESSION = requests.Session()
_SHAPE_ERRORS = (KeyError, TypeError, ValueError, AttributeError)


@dataclass(frozen=True, slots=True)
class DecisionModel:
    provider: str  # GOOGLE, CLOUDFLARE or NETLIFY (our proxy for Jev of TypeSafe)
    model: str
    key: str = ""  # another variable for the key: a second Google account

    @property
    def name(self) -> str:
        return f"{self.model} ({self.provider.capitalize()})"


@dataclass(frozen=True, slots=True)
class Answer:
    kind: str  # noul, choice or score
    # noul: the probability of "yes". choice: the option. score: the level, 0 is the
    # first one, and it can fall between two levels.
    value: float | str
    probabilities: dict[str, float] = field(default_factory=dict)
    confidence: float | None = None  # not every provider gives it for a noul


# ---------------------------------------------------------------- the questions


def yes_no(instructions: str, *, yes: str = "", no: str = "") -> dict:
    """`yes` and `no` say what the two answers mean, when the question is not clear."""
    question: dict = {"type": "noul", "instructions": instructions}
    if yes or no:
        question["criteria"] = {"true_description": yes, "false_description": no}
    return question


def choice(instructions: str, options: Mapping[str, str]) -> dict:
    """`options`: the name of each answer and when it is the right one."""
    return {"type": "choice", "instructions": instructions, "criteria": dict(options)}


def score(instructions: str, levels: list[str]) -> dict:
    """`levels` from the lowest to the highest."""
    return {"type": "score", "instructions": instructions, "criteria": list(levels)}


# --------------------------------------------------------------------- the call


def on_key(model: DecisionModel, key: str) -> DecisionModel:
    """The same model on another account (each Google project has its own limits)."""
    return dataclasses.replace(model, key=key)


def _value(model: DecisionModel, variable: str) -> str:
    value = os.environ.get(variable, "").strip()
    if not value:
        raise LLMError(f"{model.name}: {variable} is not set", retryable=False)
    return value


def _request(
    model: DecisionModel, text: str, questions: Mapping[str, dict]
) -> tuple[str, dict[str, str], dict]:
    """(address, headers, body)"""
    asked = dict(questions)
    if model.provider == "GOOGLE":
        key = _value(model, model.key or "GOOGLE_API_KEY")
        body = {"model": model.model, "input": text, "questions": asked}
        return GOOGLE_URL, {"x-goog-api-key": key}, body
    if model.provider == "CLOUDFLARE":
        account = _value(model, "CLOUDFLARE_ACCOUNT_ID")
        url = CLOUDFLARE_URL.format(account=account) + model.model
        key = _value(model, model.key or "CLOUDFLARE_API_KEY")
        short = model.model.rsplit("/", 1)[-1]  # "@cf/cloudflare/clef-2" -> "clef-2"
    elif model.provider == "NETLIFY":
        url = _value(model, "JEV_PROXY_URL")
        key = _value(model, model.key or "JEV_PROXY_SECRET")
        short = model.model
    else:
        raise LLMError(f"{model.name}: no client for this provider", retryable=False)
    asked = {name: _in_words(q) for name, q in asked.items()}
    body = {"model": short, "state": text, "questions": asked}
    return url, {"Authorization": f"Bearer {key}"}, body


def _in_words(question: dict) -> dict:
    """A yes/no question whose two meanings stand in its own words. Only Google takes
    them as a field; Cloudflare refuses the request (HTTP 422, 2026-12-25)."""
    if question["type"] != "noul" or "criteria" not in question:
        return question
    meaning = question["criteria"]
    words = (
        f"{question['instructions']} Yes means: {meaning['true_description']} "
        f"No means: {meaning['false_description']}"
    )
    return {"type": "noul", "instructions": words}


def decide(
    model: DecisionModel,
    text: str,
    questions: Mapping[str, dict],
    *,
    timeout: tuple[float, float] = TIMEOUT,
) -> dict[str, Answer]:
    """One answer for each question, under the same name."""
    if not questions:
        raise ValueError("there is no question to ask")
    url, headers, body = _request(model, text, questions)
    try:
        # No redirect: a key must not travel to another address.
        response = _SESSION.post(
            url, headers=headers, json=body, timeout=timeout, allow_redirects=False
        )
    except requests.ReadTimeout as exc:
        raise LLMError(f"{model.name}: no answer in time", slow=True) from exc
    except requests.RequestException as exc:
        # Also a connection that never opened (ConnectTimeout): not the model's fault.
        # Only the kind of failure: the text of `exc` holds the address, and the
        # address of Cloudflare holds our account number.
        kind = exc.__class__.__name__
        raise LLMError(f"{model.name}: request failed ({kind})") from exc
    if response.status_code != 200:
        raise error_from_response(response, model.name)
    try:
        found = response.json()
        found = found.get("result", found)["answers"]
        return {name: _answer(q, found[name]) for name, q in questions.items()}
    except _SHAPE_ERRORS as exc:
        raise LLMError(
            f"{model.name}: an answer is missing or not allowed: "
            f"{truncate(response.text)}"
        ) from exc


def _probability(value: object) -> float:
    number = float(value)  # type: ignore[arg-type]
    if not 0.0 <= number <= 1.0:
        raise ValueError(f"{number} is not a probability")
    return number


def _answer(question: dict, raw: dict) -> Answer:
    kind = question["type"]
    confidence = raw.get("confidence")
    if kind == "noul":
        return Answer(kind, _probability(raw["noul"]), {}, confidence)
    chances = {str(k): _probability(v) for k, v in raw["probabilities"].items()}
    criteria = question["criteria"]
    allowed = {str(i) for i in range(len(criteria))} if kind == "score" else {*criteria}
    if not {*chances} <= allowed:
        raise ValueError("a probability for an answer that we did not offer")
    if kind == "choice":
        if raw["choice"] not in allowed:
            raise ValueError(f"{raw['choice']!r} is not one of the options")
        return Answer(kind, raw["choice"], chances, confidence)
    value = float(raw["score"])
    if not 0.0 <= value <= len(criteria) - 1:
        raise ValueError(f"{value} is not a level")
    return Answer(kind, value, chances, confidence)
