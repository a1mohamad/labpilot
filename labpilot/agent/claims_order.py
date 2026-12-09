"""The answer of the claims rank call (D167): claim numbers, most important first."""

import logging

from labpilot.agent._schema import index
from labpilot.agent.errors import ClaimsError

logger = logging.getLogger(__name__)

RANK_TOOL_NAME = "order_claims"


def rank_schema() -> dict[str, object]:
    return {
        "type": "object",
        "properties": {"order": {"type": "array", "items": {"type": "integer"}}},
        "required": ["order"],
    }


def read_order(arguments: dict[str, object], count: int) -> tuple[int, ...]:
    """Every claim number once: the model's order, then the numbers it left out.

    A number out of range or given twice is skipped. The numbers the model left
    out follow in their own order, so no claim is lost before the cut. An answer
    with no usable number is wrong, so the next tier is asked.
    """
    items = arguments.get("order")
    if not isinstance(items, list):
        raise ClaimsError(f"'order' must be a list, got {type(items).__name__}")

    order: list[int] = []
    seen: set[int] = set()
    for item in items:
        found = index(item, count)
        if found is not None and found not in seen:
            order.append(found)
            seen.add(found)
    if not order:
        raise ClaimsError("the order names no claim")

    missing = [number for number in range(count) if number not in seen]
    if missing:
        logger.warning("the order left out %d of %d claims", len(missing), count)
    return (*order, *missing)
