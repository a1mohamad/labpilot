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
        turn_wait=found.turn_wait,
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


# A reader needs 8 to 27 seconds (M139). In 35 saved bug checks an older strong model
# answered 20 times, 18 of them within 85 seconds, so a day without the first model
# still ends here.
STRONG_READER_SECONDS = 85.0
# The same two for a comparison: its first model needs 12 to 21 seconds, the second one
# finished all of 16 readings in 10 to 44 (M137, M134). Started at once, the second one
# would take the account that the answer needs a few seconds later.
STRONG_COMPARE_SECONDS = 45.0
STRONG_COMPARE_HELP = 20.0
# The account of some strong free models rests for 8 to 10 seconds after each call. A
# bug check that did not wait for 2 of them had no strong reader at all (2026-12-26).
STRONG_READER_WAIT = 10.5


def two_readers(client: Any) -> tuple[Any, Any]:
    """Two readers of the same code for a bug check; each one gets its own instruction.

    Both walk the same route, so the model that finds most leads both. Before, a quick
    model read beside a strong one; it found nothing that the new first model did not
    find too (M139). It still rescues a reader that is nearly out of time.
    """
    if not getattr(client, "chain", None):
        return client, client
    reader = replace(
        client,
        total_budget=min(client.total_budget, STRONG_READER_SECONDS),
        turn_wait=STRONG_READER_WAIT,
    )
    return reader, reader


def _strong_and_quick(client: Any) -> tuple[Any, Any] | None:
    """The client without its quick family, and that quick family alone. None when there
    is no quick model of another family than the first one."""
    chain = getattr(client, "chain", None)
    if not chain:
        return None
    lead = routes.family_of(chain[0])
    quick = tuple(tier for tier in client.rescue if routes.family_of(tier) != lead)
    if not quick:
        return None
    families = {routes.family_of(tier) for tier in quick}
    others = tuple(tier for tier in chain if routes.family_of(tier) not in families)
    return (
        replace(client, chain=others, rescue=()),
        replace(client, chain=quick, rescue=()),
    )


def compare_readers(client: Any) -> tuple[Any, Any | None]:
    """(who does both readings, a STRONG model of another family for one more or None).

    A strong model names far more of what the same code shows: 17 of 18 facts where the
    quick one named 10 (M131). But it needs some seconds more, and in a race the quick
    one is always first. So these two do not race: their lists are joined.
    """
    both = _strong_and_quick(client)
    if both is None:
        return client, None
    strong, quick = both
    return (
        # Behind the quick model stand the others, for a day when it is used up.
        replace(quick, chain=(*quick.chain, *strong.chain)),
        replace(
            strong,
            total_budget=STRONG_COMPARE_SECONDS,
            hedge_after=STRONG_COMPARE_HELP,
            turn_wait=STRONG_READER_WAIT,
        ),
    )
