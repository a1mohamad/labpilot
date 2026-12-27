from __future__ import annotations

import json
import re

from labpilot._text import truncate
from labpilot.llm.contracts import Tool
from labpilot.llm.errors import LLMError


def json_fallback(tool: Tool) -> str:
    return (
        f"Answer by calling the function {tool.name}. If you cannot call a "
        "function, answer with only one JSON object that matches this schema, "
        f"and no other text:\n{json.dumps(tool.parameters)}"
    )


# A backslash, and the rest of a real JSON escape when it begins one.
_ESCAPE = re.compile(r'\\(["\\/bfnrt]|u[0-9a-fA-F]{4})?')


def _decode(text: str, *, whole: bool) -> object:
    """The JSON value at the start of `text`. `whole`: nothing may stand behind it.

    A model copies a line of a paper or of code into its answer as it stands there, with
    its single backslashes (LaTeX, a regex, a path) or its tabs. That is not valid JSON,
    and one such line refused a whole good answer (M137). So a text that cannot be read
    is read once more, with every backslash that begins no escape as a real one.
    """

    def read(text: str, strict: bool) -> object:
        decoder = json.JSONDecoder(strict=strict)
        return decoder.decode(text) if whole else decoder.raw_decode(text)[0]

    try:
        return read(text, strict=True)
    except ValueError:
        mended = _ESCAPE.sub(lambda m: m[0] if m[1] else r"\\", text)
        return read(mended, strict=False)


def read_object(text: str, source: str) -> dict[str, object]:
    start = text.find("{")
    if start == -1:
        raise LLMError(
            f"{source}: the answer holds no JSON object: {truncate(text)}",
            retryable=False,
        )

    try:
        value = _decode(text[start:], whole=False)
    except ValueError as exc:
        raise LLMError(
            f"{source}: the JSON object is not valid: {truncate(text)}",
            retryable=False,
        ) from exc

    return value


def read_arguments(raw: object, source: str) -> dict[str, object]:
    if isinstance(raw, dict):
        return raw

    if isinstance(raw, str):
        try:
            value = _decode(raw, whole=True)
        except ValueError as exc:
            raise LLMError(
                f"{source}: the function arguments are not JSON: {truncate(raw)}",
                retryable=False,
            ) from exc
        if isinstance(value, dict):
            return value

    raise LLMError(
        f"{source}: the function arguments are not an object: {truncate(str(raw))}",
        retryable=False,
    )
