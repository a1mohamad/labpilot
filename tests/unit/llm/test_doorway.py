"""After a broken connection the next ones open one after the other (M147)."""

import threading

import pytest

from labpilot.llm import _doorway


@pytest.fixture
def waits(monkeypatch):
    """The clock stands still, and every wait is only written down."""
    slept = []
    monkeypatch.setattr(_doorway, "_next_start", 0.0)
    monkeypatch.setattr(_doorway, "_careful_until", 0.0)
    monkeypatch.setattr(_doorway.time, "monotonic", lambda: 100.0)
    monkeypatch.setattr(_doorway.time, "sleep", slept.append)
    return slept


def four_at_once():
    together = [threading.Thread(target=_doorway.wait_for_turn) for _ in range(4)]
    for one in together:
        one.start()
    for one in together:
        one.join()


def test_on_a_good_network_nobody_waits(waits):
    four_at_once()
    assert waits == []


def test_after_a_break_calls_of_the_same_moment_open_one_after_the_other(waits):
    _doorway.connection_broke()
    four_at_once()
    assert sorted(waits) == pytest.approx([0.3, 0.6, 0.9])  # the first one waits not


def test_a_call_that_is_alone_waits_for_nothing(waits, monkeypatch):
    _doorway.connection_broke()
    _doorway.wait_for_turn()
    monkeypatch.setattr(_doorway.time, "monotonic", lambda: 101.0)
    _doorway.wait_for_turn()
    assert waits == []


def test_after_ten_quiet_minutes_the_network_is_good_again(waits, monkeypatch):
    _doorway.connection_broke()
    later = 100.0 + _doorway.CAREFUL_SECONDS
    monkeypatch.setattr(_doorway.time, "monotonic", lambda: later)
    four_at_once()
    assert waits == []
