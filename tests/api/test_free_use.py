"""A counter may never stop a question."""

import psycopg

from labpilot.api.free_use import DatabaseLedger


class Pool:
    def __init__(self, error=None):
        self.error, self.rows = error, []

    def connection(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, sql, given):
        if self.error:
            raise self.error
        self.rows.append(given)
        return self

    def fetchone(self):
        return (100.0 + sum(row[2] for row in self.rows),)


def test_the_total_is_the_one_of_the_database():
    ledger = DatabaseLedger(Pool())
    assert ledger.add("neurons", "2026-12-26", 5) == 105.0


def test_a_silent_database_leaves_the_count_of_this_program():
    ledger = DatabaseLedger(Pool(psycopg.OperationalError("gone")))
    ledger.add("neurons", "2026-12-26", 5)
    assert ledger.add("neurons", "2026-12-26", 2) == 7
