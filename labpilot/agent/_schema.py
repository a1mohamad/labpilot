"""What the tool schemas and their readers share."""

from collections.abc import Sequence


def list_schema(
    key: str, properties: dict[str, object], required: list[str]
) -> dict[str, object]:
    """A tool that answers with one list of objects, under `key`."""
    return {
        "type": "object",
        "properties": {
            key: {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                },
            }
        },
        "required": [key],
    }


def number(value: object) -> int | None:
    # bool is an int in Python; a model that writes true is not naming a part.
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def index(value: object, below: int) -> int | None:
    """The number, when it is one of 0 .. below - 1."""
    found = number(value)
    return found if found is not None and 0 <= found < below else None


def counted(value: object, count: int) -> int | None:
    """The place (from 0) of a thing that a prompt numbers from 1 to `count`. Some
    models write the number as a text, "2": that is the same number."""
    if isinstance(value, str) and value.strip().isdecimal():
        value = int(value)
    found = number(value)
    return found - 1 if found is not None and 1 <= found <= count else None


def is_located(item: object) -> bool:
    """An item with a text, a part number and a quote, each of the right type."""
    return (
        isinstance(item, dict)
        and isinstance(item.get("text"), str)
        and number(item.get("part")) is not None
        and isinstance(item.get("quote"), str)
    )


def object_of(fields: dict, required: Sequence[str]) -> dict[str, object]:
    return {"type": "object", "properties": fields, "required": list(required)}


def list_of(fields: dict, required: Sequence[str]) -> dict[str, object]:
    return {"type": "array", "items": object_of(fields, required)}


def rows(value: object) -> list[dict]:
    """The objects of a list that a model wrote; anything else is left out."""
    items = value if isinstance(value, list) else []
    return [item for item in items if isinstance(item, dict)]


def one_line(value: object) -> str:
    return " ".join(value.split()) if isinstance(value, str) else ""


def texts(value: object, limit: int) -> tuple[str, ...]:
    items = value if isinstance(value, list) else []
    return tuple(dict.fromkeys(filter(None, map(one_line, items))))[:limit]
