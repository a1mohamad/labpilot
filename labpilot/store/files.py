from __future__ import annotations

from collections.abc import Mapping

import psycopg

_INSERT = "insert into files (artifact_id, source, text) values (%s, %s, %s)"
# The order of the paths, so a prompt that lists the files is the same every time.
_READ = "select source, text from files where artifact_id = %s order by source"
_HAS_TABLE = "select to_regclass('files') is not null"


def write_files(
    conn: psycopg.Connection, artifact_id: str, files: Mapping[str, str]
) -> None:
    """The whole texts of an artifact. Its row must exist; the texts go with it. One
    statement at a time: a big message in pipeline mode breaks over SSL (libpq #18907).
    """
    for source, text in files.items():
        # Postgres text cannot hold a NUL, and a file that has one is still readable.
        conn.execute(_INSERT, (artifact_id, source, text.replace("\x00", "")))


def read_files(conn: psycopg.Connection, artifact_id: str) -> dict[str, str]:
    """Every file of an artifact with its text; {} for one that was stored before the
    texts were kept, and on a database that does not have the table yet."""
    rows = conn.execute(_HAS_TABLE).fetchone()
    if not rows or not rows[0]:
        return {}
    return dict(conn.execute(_READ, (artifact_id,)).fetchall())
