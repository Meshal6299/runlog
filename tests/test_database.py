import sqlite3

import pytest

from runlog.database import get_connection


def test_foreign_keys_enforced(client):
    conn = get_connection()
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "insert into runs (user_id, run_date, distance_km, duration_seconds) "
            "values (999, '2026-11-15', 5, 1500)"
        )
    conn.close()