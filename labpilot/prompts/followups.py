"""The last answer of a chat, as the next prompt shows it."""

# The shortest cut of an answer, for a caller that wants only its end.
LAST_ANSWER_CHARS = 2_000
# The chat keeps the WHOLE last answer, and the answer prompt reads all of it (D104): a
# report is about 10,000 to 20,000 characters, and a follow-up such as "fix bug 3"
# needs the part that names bug 3. This is only a cap.
KEPT_ANSWER_CHARS = 20_000


def last_answer_excerpt(text: str, chars: int = LAST_ANSWER_CHARS) -> str:
    """The END of an answer, because an offer or a list of options comes last.

    The result is never longer than `chars`, so cutting it again changes
    nothing.
    """
    text = text.strip()
    if len(text) <= chars:
        return text
    return "…" + text[-(chars - 1) :]


def kept_answer(text: str) -> str:
    """The last answer as the chat keeps it: whole, up to KEPT_ANSWER_CHARS."""
    return last_answer_excerpt(text, KEPT_ANSWER_CHARS)


def last_answer_block(last_answer: str, chars: int = LAST_ANSWER_CHARS) -> str:
    answer = last_answer_excerpt(last_answer, chars)
    return f"The last answer the tool gave:\n{answer}" if answer else ""
