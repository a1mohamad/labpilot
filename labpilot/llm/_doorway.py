"""Calls that begin in the same moment open their connections one after the other.

A step sends two to six calls at once. On a VPN that breaks connections which open
together, 48 of 72 first tries worked; a third of a second apart, 47 of 48 (M147). A
broken start costs a repeat of a second or more, or the whole model. So each new call
waits until the one before it has had its moment: the last of three waits 0.6 seconds,
and one call alone waits for nothing.
"""

from __future__ import annotations

import threading
import time

GAP_SECONDS = 0.3

_lock = threading.Lock()
_next_start = 0.0


def wait_for_turn() -> None:
    """Return when this call may open its connection."""
    global _next_start
    with _lock:
        now = time.monotonic()
        start = max(now, _next_start)
        _next_start = start + GAP_SECONDS
    if start > now:
        time.sleep(start - now)
