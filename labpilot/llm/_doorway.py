"""After a broken connection, calls open theirs one after the other for a while.

A step sends two to six calls at the same moment. A VPN has minutes in which connections
that open together break: 48 of 72 first tries worked, and a third of a second apart 47
of 48 (M147). A broken start costs a repeat, or the whole model. In a good minute all of
them work together too, so then nobody waits.
"""

from __future__ import annotations

import threading
import time

GAP_SECONDS = 0.3
CAREFUL_SECONDS = 600.0

_lock = threading.Lock()
_next_start = 0.0
_careful_until = 0.0


def connection_broke() -> None:
    """The next calls keep a distance."""
    global _careful_until
    with _lock:
        _careful_until = time.monotonic() + CAREFUL_SECONDS


def wait_for_turn() -> None:
    """Return when this call may open its connection."""
    global _next_start
    with _lock:
        now = time.monotonic()
        if now >= _careful_until:
            return
        start = max(now, _next_start)
        _next_start = start + GAP_SECONDS
    if start > now:
        time.sleep(start - now)
