"""The count of the free allowances in Postgres: a restart does not forget it."""

import pytest

from labpilot.store import add_free_use

pytestmark = pytest.mark.database


def test_the_use_is_added_up_for_each_pool_and_period(db):
    assert add_free_use(db, "neurons", "2026-12-26", 3.5) == 3.5
    assert add_free_use(db, "neurons", "2026-12-26", 1.5) == 5.0
    assert add_free_use(db, "neurons", "2026-12-27", 1.0) == 1.0
    assert add_free_use(db, "credits", "2026-12", 0.0) == 0.0
    assert add_free_use(db, "neurons", "2026-12-26", 0.0) == 5.0
