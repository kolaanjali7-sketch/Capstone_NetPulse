import sqlite3
from pathlib import Path

import pytest

from app.db.models import AlertRow, DeviceRow
from scripts.seed_alerts import DEMO_MESSAGES, update_demo_alerts


def test_seed_is_repeatable_and_cleanup_preserves_other_data(database):
    with database.begin() as session:
        for device_id in ("a", "b", "c"):
            session.add(DeviceRow(device_id=device_id, name=device_id, device_type="router",
                                  ip_address="10.0.0.1", status="online"))
        session.add(AlertRow(device_id="a", message="real", timestamp="2025-01-01T00:00:00+00:00"))
        path = Path(session.get_bind().url.database)
    backup, ids = update_demo_alerts(path)
    assert len(ids) == 4
    with sqlite3.connect(backup) as connection:
        assert connection.execute("SELECT COUNT(*) FROM alerts").fetchone()[0] == 1
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    _, second_ids = update_demo_alerts(path)
    assert second_ids == ids
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM alerts").fetchone()[0] == 5
        assert connection.execute("SELECT device_id, COUNT(*) FROM alerts WHERE message LIKE '[NETPULSE H7 DEMO%' GROUP BY device_id ORDER BY device_id").fetchall() == [
            ("a", 2), ("b", 1), ("c", 1)
        ]
    _, removed = update_demo_alerts(path, cleanup=True)
    assert sorted(removed) == sorted(ids)
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT message FROM alerts").fetchall() == [("real",)]
        assert connection.execute("SELECT COUNT(*) FROM devices").fetchone()[0] == 3


def test_seed_rejects_empty_database_without_modifying_it(database):
    with database() as session:
        path = Path(session.get_bind().url.database)
    with pytest.raises(RuntimeError, match="At least one"):
        update_demo_alerts(path)
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM alerts").fetchone()[0] == 0


def test_seed_restores_missing_repeat_for_original_device(database):
    with database.begin() as session:
        session.add(DeviceRow(device_id="b", name="b", device_type="router",
                              ip_address="10.0.0.1", status="online"))
        path = Path(session.get_bind().url.database)
    update_demo_alerts(path)
    with database.begin() as session:
        session.query(AlertRow).filter(AlertRow.message == DEMO_MESSAGES[1]).delete()
        session.add(DeviceRow(device_id="a", name="a", device_type="router",
                              ip_address="10.0.0.2", status="online"))
    update_demo_alerts(path)
    with sqlite3.connect(path) as connection:
        rows = connection.execute(
            "SELECT device_id FROM alerts WHERE message IN (?, ?) ORDER BY message",
            DEMO_MESSAGES[:2],
        ).fetchall()
    assert rows == [("b",), ("b",)]
