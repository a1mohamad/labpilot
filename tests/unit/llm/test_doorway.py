"""New connections open one after the other (M147)."""

import threading

import pytest

from labpilot.llm import _doorway


@pytest.fixture
def waits(monkeypatch):
    """The clock stands still, and every wait is only written down."""
    slept = []
    monkeypatch.setattr(_doorway, "GAP_SECONDS", 0.3)
    monkeypatch.setattr(_doorway, "_next_start", 0.0)
    monkeypatch.setattr(_doorway.time, "monotonic", lambda: 100.0)
    monkeypatch.setattr(_doorway.time, "sleep", slept.append)
    return slept


def test_calls_of_the_same_moment_open_one_after_the_other(waits):
    together = [threading.Thread(target=_doorway.wait_for_turn) for _ in range(4)]
    for one in together:
        one.start()
    for one in together:
        one.join()
    assert sorted(waits) == pytest.approx(
        [0.3, 0.6, 0.9]
    )  # the first one waits for none


def test_a_call_that_is_alone_waits_for_nothing(waits, monkeypatch):
    _doorway.wait_for_turn()
    monkeypatch.setattr(_doorway.time, "monotonic", lambda: 101.0)
    _doorway.wait_for_turn()
    assert waits == []
