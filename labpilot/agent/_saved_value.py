"""A small base for the values that a chat saves."""

from dataclasses import fields


def with_tuples(value: object) -> None:
    """Turn every list field of a frozen dataclass back into a tuple.

    The saver writes a tuple as a list, so a value that was saved comes back with
    lists: it is not equal to itself any more and cannot be put in a set. Called from
    `__post_init__`, so it holds for a value from the database and for one from code.
    """
    for field in fields(value):  # type: ignore[arg-type]
        held = getattr(value, field.name)
        if isinstance(held, list):
            object.__setattr__(value, field.name, tuple(held))
