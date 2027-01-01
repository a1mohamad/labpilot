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


# In 35 saved bug checks the strong reader answered 20 times: in 35 to 96 seconds, 18 of
# them within 85. When it says nothing, the quick reader has been done for a minute.
STRONG_READER_SECONDS = 85.0
# The same for a comparison, whose strong model thinks less: it finished all of 16
# readings in 10 to 44 seconds (M134), and more time gave no fact (M137).
STRONG_COMPARE_SECONDS = 45.0
# When the next strong model starts beside the first one, which needs 12 to 21 seconds
# (M137). It has another account, so a silent or busy first one costs little; started at
# once it would take the account that the answer needs a few seconds later.
STRONG_COMPARE_HELP = 20.0
# The account of the strongest free models rests for 8 to 10 seconds after each call. A
# bug check that did not wait for 2 of them had no strong reader at all (2026-12-26).
STRONG_READER_WAIT = 10.5


def two_readers(client: Any) -> tuple[Any, ...]:
    """The client, and beside it a QUICK model of another family on the same text.

    On 11 saved bug checks the strong reader named 13 of 39 facts, the quick one 8, and
    both together 18; in 6 of them the strong one had no answer after 100 seconds
    (M117). A rescue would only ask the quick model a second time, so there is none.
    """
    chain = getattr(client, "chain", None)
    if not chain:
        return (client,)
    lead = routes.family_of(chain[0])
    quick = tuple(tier for tier in client.rescue if routes.family_of(tier) != lead)
    if not quick:
        return (client,)
    seconds = min(client.total_budget, STRONG_READER_SECONDS)
    wait = STRONG_READER_WAIT
    strong = replace(client, rescue=(), total_budget=seconds, turn_wait=wait)
    return strong, replace(client, chain=quick, rescue=())


def compare_readers(client: Any) -> tuple[Any, Any | None]:
    """(who does both readings, a STRONG model of another family for one more or None).

    A strong model names far more of what the same code shows: 17 of 18 facts where the
    quick one named 10 (M131). But it needs about 10 seconds more, and in a race the
    quick one is always first. So nobody races here: the lists are joined.
    """
    readers = two_readers(client)
    if len(readers) < 2:
        return client, None
    strong, quick = readers
    families = {routes.family_of(tier) for tier in quick.chain}
    others = tuple(t for t in client.chain if routes.family_of(t) not in families)
    return (
        # Behind the quick model stand the others, for a day when it is used up.
        replace(quick, chain=(*quick.chain, *others)),
        replace(
            strong,
            chain=others,
            total_budget=STRONG_COMPARE_SECONDS,
            hedge_after=STRONG_COMPARE_HELP,
        ),
    )


# A reader of the loop needs 22 seconds in the middle (96 readings, 2026-12-31). After
# this time a second one starts beside it, and after the last one the job is tried once
# more in the next pass.
JOB_HELP = 25.0
JOB_SECONDS = 60.0


def job_reader(client: Any) -> Any:
    """Who works on the jobs of the loop: the QUICK model, our main one, and the strong
    ones behind it for a day when it is used up. The strong accounts are kept for the
    judges and for the answer: a loop has up to 40 readings."""
    readers = two_readers(client)
    if len(readers) < 2:
        return client
    _, quick = readers
    families = {routes.family_of(tier) for tier in quick.chain}
    others = tuple(t for t in client.chain if routes.family_of(t) not in families)
    return replace(
        quick,
        chain=(*quick.chain, *others),
        total_budget=JOB_SECONDS,
        hedge_after=JOB_HELP,
    )


# When every writer failed, one more gets its own time: an answer of the quick model is
# worth far more than an error after four minutes of work (2026-12-31: two strong models
# sent an empty text, and the time was over before a reliable one was asked).
LAST_WRITER_SECONDS = 45.0


def last_writer(client: Any) -> Any | None:
    """The model with the most separate accounts, alone: they are never all busy."""
    chain = getattr(client, "chain", None)
    if not chain:
        return None
    keys: dict[str, set[str]] = {}
    for tier in chain:
        account = getattr(tier, "api_key_env", "")
        keys.setdefault(routes.family_of(tier), set()).add(account)
    best = max(keys, key=lambda family: len(keys[family]))
    return replace(
        client,
        chain=tuple(tier for tier in chain if routes.family_of(tier) == best),
        rescue=(),
        total_budget=LAST_WRITER_SECONDS,
        at_least=LAST_WRITER_SECONDS,
        hedge_after=LAST_WRITER_SECONDS / 3,
    )
