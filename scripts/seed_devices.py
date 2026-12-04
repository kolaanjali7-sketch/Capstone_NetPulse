#!/usr/bin/env python
"""Seed NetPulse database with 15 demo devices, idempotent by name."""

from sqlalchemy import select

from app.db.database import SessionLocal
from app.db.models import DeviceRow
from app.models import DeviceResponse

SEED_DEVICES = [
    ("Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("Office-Router-03", "router", "192.168.60.13", "online"),
    ("Edge-Router-04", "router", "192.168.60.14", "online"),
    ("Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("App-Server-01", "server", "172.16.60.31", "online"),
    ("Database-Server-02", "server", "172.16.60.32", "online"),
    ("Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("File-Server-04", "server", "172.16.60.34", "online"),
    ("Monitoring-Server-05", "server", "172.16.60.35", "online"),
]


def seed_devices() -> tuple[int, int]:
    """
    Insert 15 demo devices into NetPulse, idempotent by name.
    Returns (inserted_count, skipped_count).
    """
    session = SessionLocal()
    try:
        inserted = 0
        skipped = 0
        for name, device_type, ip_address, status in SEED_DEVICES:
            existing = session.scalar(
                select(DeviceRow).where(DeviceRow.name == name)
            )
            if existing is not None:
                skipped += 1
                continue
            new_device = DeviceRow(
                device_id=f"{device_type.upper()[:1]}-{name}",
                name=name,
                device_type=device_type,
                ip_address=ip_address,
                status=status,
            )
            session.add(new_device)
            inserted += 1
        session.commit()
        return inserted, skipped
    finally:
        session.close()


if __name__ == "__main__":
    inserted, skipped = seed_devices()
    print(f"Inserted {inserted} demo devices, skipped {skipped} existing.")
