from labpilot.agent.act import READERS_AT_ONCE
from labpilot.store import POOL_SIZE


def test_the_pool_has_a_connection_for_every_search_that_can_run_at_once():
    # Every reader of the loop searches for its own code, one side after the other;
    # fewer connections would put the extra ones in a queue.
    assert POOL_SIZE >= READERS_AT_ONCE
