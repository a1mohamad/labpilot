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
    """Two judges that never share a model: the models of the route are dealt out in
    turn, the first to one judge, the second to the other, and so on.

    Two votes of one model are one vote: in 17 of 17 saved cases they were equal, also
    when both were wrong (2026-12-25). So a judge whose models all fail stays silent,
    and then nothing is "proven".
    """
    chain = getattr(client, "chain", None)
    models = list(dict.fromkeys(routes.family_of(tier) for tier in chain or ()))
    if len(models) < 2:
        return client, client

    def judge(turn: int) -> Any:
        mine = set(models[turn::2])
        return replace(
            client,
            chain=tuple(t for t in client.chain if routes.family_of(t) in mine),
            rescue=tuple(t for t in client.rescue if routes.family_of(t) in mine),
        )

    return judge(0), judge(1)


# 19 of 20 readings took 8 to 23 seconds (M139). Then the quick model starts beside a
# late one, also on a day when the account of the first model is used up. It needs 23 to
# 33. With the old limit of 85 a check waited 68 seconds for one lost reader.
READER_SECONDS = 60.0
READER_HELP = 35.0  # how long before the end the quick model starts
# The same for a comparison: its first strong model needs 12 to 21 seconds, the second
# one finished all of 16 readings in 10 to 44 (M137, M134). More time gave no fact.
STRONG_COMPARE_SECONDS = 45.0
# When the second one starts, on another account. Started at once it would take the
# account that the answer needs a few seconds later.
STRONG_COMPARE_HELP = 20.0
# The account of some strong free models rests for 8 to 10 seconds after each call. A
# bug check that did not wait for 2 of them had no strong reader at all (2026-12-26).
READER_WAIT = 10.5


def two_readers(client: Any) -> tuple[Any, Any]:
    """Two readers of the same code for a bug check; each one gets its own instruction.

    The model that finds most leads both; a quick model beside it found nothing that it
    did not find too (M139). But its account gives about 200 calls an hour, and it came
    on a free list. So behind it the first reader has the strong models, and the second
    one the quick model, which reads at once when the first model cannot.
    """
    if not getattr(client, "chain", None):
        return client, client
    lead = routes.family_of(client.chain[0])
    leaders = tuple(t for t in client.chain if routes.family_of(t) == lead)
    others = tuple(t for t in client.chain if t not in (*leaders, *client.rescue))
    reader = replace(
        client,
        total_budget=min(client.total_budget, READER_SECONDS),
        rescue_seconds=READER_HELP,
        turn_wait=READER_WAIT,
    )
    return reader, replace(reader, chain=(*leaders, *client.rescue, *others))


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
            turn_wait=READER_WAIT,
        ),
    )
