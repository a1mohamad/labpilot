"""The count of the free allowances, kept in the database of the app.

A question may never wait or fail because of a counter. So when the database does not
answer, the count of this program is used, and the log says it.
"""

from __future__ import annotations

import logging

import psycopg
from psycopg_pool import ConnectionPool

from labpilot.llm import InMemory
from labpilot.store import add_free_use

logger = logging.getLogger(__name__)


class DatabaseLedger:
    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool
        self._here = InMemory()

    def add(self, pool: str, period: str, amount: float) -> float:
        here = self._here.add(pool, period, amount)
        try:
            with self._pool.connection() as conn:
                return add_free_use(conn, pool, period, amount)
        except psycopg.Error:
            logger.warning("the free use of %s is not in the database", pool)
            return here
