from dataclasses import replace
from typing import Any

from labpilot.llm import routes


def for_task(client: Any, task: str) -> Any:
    """Return a client configured for this task's route."""
    chain = getattr(client, "chain", None)
    if chain is None:
        return client

    walk = routes.resolve(task, chain)
    found = routes.ROUTES[task]
    return replace(
        client,
        chain=walk or chain,
        call_stop=found.stop,
        hedge_after=found.hedge,
        total_budget=found.budget,
        leaves=found.leaves,
        at_least=found.at_least,
        rescue=routes.rescue(task, chain),
        rescue_seconds=routes.RESCUE_SECONDS[routes.TASKS[task].kind],
    )


def two_voices(client: Any) -> tuple[Any, Any]:
    """The client, and the same one with its leading MODEL at the end of the chain.

    Two votes of one model are one vote: in 17 of 17 saved cases they were equal, also
    when both were wrong (2026-12-25). The order of the route itself does not change.
    """
    chain = getattr(client, "chain", None)
    if not chain:
        return client, client
    lead = routes.family_of(chain[0])
    others = tuple(tier for tier in chain if routes.family_of(tier) != lead)
    leaders = tuple(tier for tier in chain if routes.family_of(tier) == lead)
    # The rescue too: the same quick model in both voices would prove a bug alone.
    quick = tuple(tier for tier in client.rescue if routes.family_of(tier) != lead)
    return client, replace(client, chain=(*others, *leaders), rescue=quick)
