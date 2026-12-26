from __future__ import annotations

import psycopg

# One statement, so two programs that count at the same moment lose nothing.
_ADD = """
    insert into free_use (pool, period, used)
    values (%s, %s, %s)
    on conflict (pool, period) do update set used = free_use.used + excluded.used
    returning used
"""


def add_free_use(
    conn: psycopg.Connection, pool: str, period: str, amount: float
) -> float:
    """Add `amount` to what was used of `pool` in this day or month; the new total."""
    row = conn.execute(_ADD, (pool, period, amount)).fetchone()
    return 0.0 if row is None else float(row[0])
