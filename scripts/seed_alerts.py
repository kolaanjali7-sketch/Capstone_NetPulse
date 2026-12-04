"""Seed or remove only the explicitly marked Hands-on 7 demonstration alerts."""

import argparse
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

DEMO_MESSAGES = (
    "[NETPULSE H7 DEMO 1] Repeated device alert A",
    "[NETPULSE H7 DEMO 2] Repeated device alert B",
    "[NETPULSE H7 DEMO 3] Device alert C",
    "[NETPULSE H7 DEMO 4] Device alert D",
)


def update_demo_alerts(database: Path, cleanup: bool = False) -> tuple[Path, list[int]]:
    database = database.resolve()
    if not database.is_file():
        raise FileNotFoundError(f"Database does not exist: {database}")

    with closing(sqlite3.connect(database)) as connection, connection:
        for table, required in {
            "devices": {"device_id"},
            "alerts": {"id", "device_id", "message", "timestamp"},
        }.items():
            columns = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
            if not required <= columns:
                raise RuntimeError(f"Missing required {table} table or columns")

        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        backup = database.with_name(f"{database.stem}.backup-{stamp}.db")
        with closing(sqlite3.connect(backup)) as destination:
            connection.backup(destination)

        connection.execute("BEGIN IMMEDIATE")
        placeholders = ",".join("?" for _ in DEMO_MESSAGES)
        existing = connection.execute(
            f"SELECT id, device_id, message FROM alerts WHERE message IN ({placeholders})",
            DEMO_MESSAGES,
        ).fetchall()
        if cleanup:
            connection.execute(
                f"DELETE FROM alerts WHERE message IN ({placeholders})", DEMO_MESSAGES
            )
            return backup, [row[0] for row in existing]

        devices = [row[0] for row in connection.execute(
            "SELECT device_id FROM devices ORDER BY device_id LIMIT 3"
        )]
        if not devices:
            raise RuntimeError("At least one existing device is required for demo alerts")

        by_message = {}
        for alert_id, device_id, message in existing:
            if message in by_message:
                raise RuntimeError(f"Duplicate demo marker found: {message}")
            if connection.execute(
                "SELECT 1 FROM devices WHERE device_id = ?", (device_id,)
            ).fetchone() is None:
                raise RuntimeError(f"Demo alert {alert_id} references a missing device")
            by_message[message] = (alert_id, device_id)

        first = by_message.get(DEMO_MESSAGES[0])
        second = by_message.get(DEMO_MESSAGES[1])
        if first and second and first[1] != second[1]:
            raise RuntimeError("Repeated demo alerts reference different devices")
        repeated_device = (first or second)[1] if first or second else devices[0]
        targets = [repeated_device, repeated_device, *devices[1:]]
        for message, device_id in zip(DEMO_MESSAGES, targets):
            if message not in by_message:
                cursor = connection.execute(
                    "INSERT INTO alerts (device_id, message, timestamp) VALUES (?, ?, ?)",
                    (device_id, message, datetime.now(timezone.utc).isoformat()),
                )
                by_message[message] = (cursor.lastrowid, device_id)
        return backup, [by_message[message][0] for message in DEMO_MESSAGES if message in by_message]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=Path("netpulse.db"))
    parser.add_argument("--cleanup", action="store_true", help="remove only marked demo alerts")
    args = parser.parse_args()
    backup, ids = update_demo_alerts(args.database, args.cleanup)
    print(f"Backup: {backup}")
    print(f"{'Removed' if args.cleanup else 'Demo'} alert IDs: {ids}")


if __name__ == "__main__":
    main()
