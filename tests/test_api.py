import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.devices import get_device_service
from app.services.device_service import DeviceService


@pytest.fixture
def client():
    service = DeviceService(InMemoryDeviceRepository())
    app.dependency_overrides[get_device_service] = lambda: service
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_walkthrough_and_error_responses(client: TestClient) -> None:
    device = {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
        "status": "online",
    }
    assert client.get("/health").json() == {"status": "ok"}
    assert client.post("/devices", json=device).status_code == 201
    duplicate = client.post("/devices", json=device)
    assert duplicate.status_code == 409
    assert duplicate.json() == {"detail": "Device ID already exists"}
    assert client.get("/devices").json() == [device]
    assert client.get("/devices/RTR-101").json() == device
    missing = client.get("/devices/missing")
    assert missing.status_code == 404
    assert missing.json() == {"detail": "Device not found"}
    assert client.patch("/devices/missing/status", json={"status": "offline"}).status_code == 404
    assert client.patch("/devices/RTR-101/status", json={"status": "unknown"}).status_code == 422
    for _ in range(2):
        response = client.patch("/devices/RTR-101/status", json={"status": "offline"})
        assert response.status_code == 200
        assert response.json()["status"] == "offline"
    alerts = client.get("/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["device_id"] == "RTR-101"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("ip_address", "not-an-ip"),
        ("ip_address", "2001:db8::1"),
        ("device_type", "printer"),
        ("status", "unknown"),
    ],
)
def test_invalid_device_returns_422(client: TestClient, field: str, value: str) -> None:
    device = {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
        "status": "online",
    }
    device[field] = value
    assert client.post("/devices", json=device).status_code == 422


def test_openapi_contract(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    paths = schema["paths"]
    assert {path: set(methods) for path, methods in paths.items()} == {
        "/devices": {"get", "post"},
        "/devices/summary": {"get"},
        "/devices/{device_id}": {"get"},
        "/devices/{device_id}/status": {"patch"},
        "/devices/{device_id}/probe": {"get"},
        "/alerts": {"get"},
        "/health": {"get"},
    }
    assert "409" in paths["/devices"]["post"]["responses"]
    assert "404" in paths["/devices/{device_id}"]["get"]["responses"]
    assert "404" in paths["/devices/{device_id}/status"]["patch"]["responses"]
    assert "404" in paths["/devices/{device_id}/probe"]["get"]["responses"]
    schemas = schema["components"]["schemas"]
    assert schemas["DeviceCreate"]["examples"]
    assert schemas["StatusUpdate"]["examples"]


def test_summary_and_probe_preserve_state(client: TestClient) -> None:
    assert client.get("/devices/summary").json() == {
        "total_devices": 0, "online_count": 0, "offline_count": 0, "device_types": [],
    }
    router = {
        "device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
        "ip_address": "192.168.10.1",
    }
    switch = {
        "device_id": "SW-102", "name": "Floor Switch", "device_type": "switch",
        "ip_address": "192.168.10.2",
    }
    assert client.post("/devices", json=router).status_code == 201
    assert client.post("/devices", json=switch).status_code == 201
    assert client.patch("/devices/RTR-101/status", json={"status": "offline"}).status_code == 200
    assert client.get("/devices/summary").json() == {
        "total_devices": 2, "online_count": 1, "offline_count": 1,
        "device_types": ["router", "switch"],
    }
    before_device = client.get("/devices/RTR-101").json()
    before_alerts = client.get("/alerts").json()
    assert len(before_alerts) == 1
    response = client.get("/devices/RTR-101/probe")
    assert response.status_code == 200
    assert response.json() == {
        "device_id": "RTR-101", "reachable": True, "simulated": True,
    }
    assert client.get("/devices/RTR-101").json() == before_device
    assert client.get("/alerts").json() == before_alerts
    missing = client.get("/devices/missing/probe")
    assert missing.status_code == 404
    assert missing.json() == {"detail": "Device not found"}
    assert client.get("/alerts").json() == before_alerts
