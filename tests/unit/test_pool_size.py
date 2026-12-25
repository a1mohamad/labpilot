from labpilot.agent.stop_rules import ACTIONS_A_TURN
from labpilot.store import POOL_SIZE

SIDES = 2


def test_the_pool_has_a_connection_for_every_search_that_can_run_at_once():
    # A turn starts at most ACTIONS_A_TURN searches, each on both sides; fewer
    # connections would put the extra ones in a queue.
    assert POOL_SIZE >= ACTIONS_A_TURN * SIDES
