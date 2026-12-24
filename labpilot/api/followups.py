from labpilot.llm import LLMResult
from labpilot.prompts import kept_answer


def last_answer_text(result: LLMResult) -> str:
    """The answer as the chat keeps it, for the next question."""
    return kept_answer(result.text)
