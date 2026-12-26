import math
from concurrent.futures import ThreadPoolExecutor

import pytest

from labpilot import clock
from labpilot.timing import in_this_context


@pytest.fixture
def now(monkeypatch):
    """The time as a number that the test moves."""
    moment = {"now": 1000.0}
    monkeypatch.setattr(clock.time, "monotonic", lambda: moment["now"])
    return moment


def test_without_a_question_there_is_no_limit():
    assert clock.seconds_left() == math.inf
    assert clock.seconds_for_checks() == math.inf
    clock.give_more(5)  # an upload or a script: nothing to do


def test_the_clock_runs_down_and_the_checks_end_before_the_answer(now):
    with clock.question_clock(100.0):
        now["now"] += 30
        assert clock.seconds_left() == 70
        assert clock.seconds_for_checks() == 70 - clock.ANSWER_SECONDS
        now["now"] += 90
        assert clock.seconds_left() == -20
    assert clock.seconds_left() == math.inf


def test_time_that_one_step_gives_is_there_for_the_steps_after_it(now):
    """The full check runs in a node with its own copy of the context, and the answer
    comes in another one: a plain value would be lost between them."""
    with clock.question_clock(100.0), ThreadPoolExecutor(1) as pool:
        pool.submit(in_this_context(clock.give_more), 50).result()
        assert pool.submit(in_this_context(clock.seconds_left)).result() == 150
