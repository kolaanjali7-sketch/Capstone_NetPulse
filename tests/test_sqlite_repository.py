from datetime import timezone

import pytest
from fastapi.testclient import TestClient

from app.db.database import get_session
from app.main import app
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


def test_persistence_across_sessions_and_app_restarts(database, admin_token):
    device = {
        "device_id": "RTR-101", "name": "Router", "device_type": "router",
        "ip_address": "192.168.10.1", "status": "online",
    }
    with TestClient(app, headers={"Authorization": f"Bearer {admin_token}"}) as client:
        assert client.post("/devices", json=device).status_code == 201
        assert client.patch("/devices/RTR-101/status", json={"status": "offline"}).status_code == 200
        assert client.patch("/devices/RTR-101/status", json={"status": "offline"}).status_code == 200
    with TestClient(app, headers={"Authorization": f"Bearer {admin_token}"}) as client:
        assert client.get("/devices/RTR-101").json()["status"] == "offline"
        alerts = client.get("/alerts").json()
        assert len(alerts) == 1
        assert alerts[0]["device_id"] == "RTR-101"
        assert alerts[0]["timestamp"].endswith("Z") or alerts[0]["timestamp"].endswith("+00:00")
        assert client.get("/devices/summary").json()["offline_count"] == 1
    with database() as session:
        alert = SQLAlchemyDeviceRepository(session).list_alerts()[0]
        assert alert.timestamp.utcoffset() == timezone.utc.utcoffset(None)


def test_unit_of_work_rolls_back_status_and_alert(database):
    with database.begin() as session:
        DeviceService(SQLAlchemyDeviceRepository(session)).register(DeviceCreate(
            device_id="RTR-101", name="Router", device_type="router",
            ip_address="192.168.10.1",
        ))

    unit_of_work = get_session()
    session = next(unit_of_work)
    service = DeviceService(SQLAlchemyDeviceRepository(session))
    service.update_status("RTR-101", "offline")
    session.flush()
    with pytest.raises(RuntimeError, match="injected failure"):
        unit_of_work.throw(RuntimeError("injected failure"))

    with database() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        assert service.get("RTR-101").status == "online"
        assert service.list_alerts() == []


def test_initial_offline_and_later_transition(database, admin_token):
    with TestClient(app, headers={"Authorization": f"Bearer {admin_token}"}) as client:
        assert client.post("/devices", json={
            "device_id": "RTR-101", "name": "Router", "device_type": "router",
            "ip_address": "192.168.10.1", "status": "offline",
        }).status_code == 201
        assert client.patch("/devices/RTR-101/status", json={"status": "offline"}).status_code == 200
        assert client.get("/alerts").json() == []
        assert client.patch("/devices/RTR-101/status", json={"status": "online"}).status_code == 200
        assert client.patch("/devices/RTR-101/status", json={"status": "offline"}).status_code == 200
        assert len(client.get("/alerts").json()) == 1


def test_commit_failure_returns_error_before_response(database, admin_token, monkeypatch):
    def fail_commit(self):
        raise RuntimeError("commit failed")

    monkeypatch.setattr(database.class_, "commit", fail_commit)
    with TestClient(app, raise_server_exceptions=False, headers={"Authorization": f"Bearer {admin_token}"}) as client:
        response = client.post("/devices", json={
            "device_id": "RTR-101", "name": "Router", "device_type": "router",
            "ip_address": "192.168.10.1", "status": "online",
        })
        assert response.status_code == 500
    with database() as session:
        assert SQLAlchemyDeviceRepository(session).list_devices() == []
