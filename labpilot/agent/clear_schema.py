"""The answer of the rewrite C12: slots, one clear question, and maybe an offer."""

from dataclasses import dataclass

from labpilot.agent.errors import ClearError

CLEAR_TOOL_NAME = "write_question"
MAX_QUESTION_CHARS = 900
MAX_ASK_CHARS = 300


@dataclass(frozen=True, slots=True)
class ClearQuestion:
    """`ask` is an OFFER to ask the person something. It never replaces the question
    and it stays rare (V33)."""

    question: str
    ask: str = ""


def clear_schema() -> dict[str, object]:
    text = {"type": "string"}
    # The slots stand before the question on purpose: the model fills them first.
    return {
        "type": "object",
        "properties": {
            "wish": text,
            "subject": text,
            "facts": text,
            "missing": {"type": "array", "items": text},
            "clear_question": text,
            "ask": text,
        },
        "required": ["wish", "subject", "missing", "clear_question"],
    }


def read_clear(arguments: dict[str, object], asked: str) -> ClearQuestion:
    written = arguments.get("clear_question")
    if not isinstance(written, str) or not written.strip():
        raise ClearError("there is no 'clear_question'")
    question = " ".join(written.split())
    # The person's own long question may come back unchanged.
    if len(question) > max(MAX_QUESTION_CHARS, len(asked) + 200):
        raise ClearError(f"the clear question is {len(question)} characters long")
    ask = arguments.get("ask")
    offer = " ".join(ask.split())[:MAX_ASK_CHARS] if isinstance(ask, str) else ""
    # An offer that only repeats the question asks nothing new.
    if offer.lower() in (question.lower(), " ".join(asked.split()).lower()):
        offer = ""
    return ClearQuestion(question, offer)
