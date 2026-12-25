from __future__ import annotations

import psycopg

# D104: what a step made for some files, saved once and read again by the next
# message or the next chat with the same files. The store keeps bytes it cannot
# read: `api/` turns the values into bytes and back.
_READ = "select kind, payload from saved_results where key = %s"

# The keys are ours and hold no wildcard, but `_` is one in LIKE: so left() compares.
_READ_LIKE = """
    select kind, payload from saved_results
    where left(key, length(%s)) = %s
    order by created_at desc
    limit %s
"""
_WRITE = """
    insert into saved_results (key, kind, payload, artifact_a, artifact_b)
    values (%s, %s, %s, %s, %s)
    on conflict (key) do update set
        kind = excluded.kind,
        payload = excluded.payload,
        created_at = now()
"""


def read_saved(conn: psycopg.Connection, key: str) -> tuple[str, bytes] | None:
    """The type name and the bytes saved under `key`, or None if none are."""
    row = conn.execute(_READ, (key,)).fetchone()
    if row is None:
        return None
    return row[0], bytes(row[1])


def read_saved_like(
    conn: psycopg.Connection, prefix: str, *, limit: int = 30
) -> list[tuple[str, bytes]]:
    """Everything saved under a key that starts with `prefix`, the newest first."""
    if not prefix:
        raise ValueError("an empty prefix would read the results of every file")
    rows = conn.execute(_READ_LIKE, (prefix, prefix, limit)).fetchall()
    return [(kind, bytes(payload)) for kind, payload in rows]


def write_saved(
    conn: psycopg.Connection,
    key: str,
    kind: str,
    payload: bytes,
    *,
    artifacts: tuple[str, ...],
) -> None:
    """Save `payload` under `key`, tied to one or two stored artifacts.

    The rows go with the artifacts (`on delete cascade`), so a file stored
    again (same id, rows written again) is analysed again and never answered
    from what its old rows said.
    """
    if not 1 <= len(artifacts) <= 2:
        raise ValueError("a saved result belongs to one or two artifacts")
    first, *rest = artifacts
    conn.execute(_WRITE, (key, kind, payload, first, rest[0] if rest else None))
