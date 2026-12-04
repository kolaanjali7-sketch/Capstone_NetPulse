import json

import pytest
import structlog
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

import app.main as main_module
from app.db.database import Base, get_session
from app.logging_config import configure_logging, redact_sensitive
from app.main import app
from app.db.models import UserRow
from app.security import create_access_token

DEVICE = {
    "device_id": "RTR-201",
    "name": "Branch Router",
    "device_type": "router",
    "ip_address": "192.168.10.21",
    "status": "online",
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    url = URL.create("sqlite", database=str(tmp_path / "trace.db"))
    engine = create_engine(url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine)
    with factory.begin() as session:
        user = UserRow(username="trace-admin", hashed_password="unused", role="admin")
        session.add(user)
        session.flush()
        token = create_access_token(user.id, user.created_at)
    monkeypatch.setattr(main_module, "engine", engine)

    def override_get_session():
        session = factory()
        try:
            yield session
            session.commit()
        except BaseException:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_session] = override_get_session
    try:
        with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def json_events(text: str) -> list[dict]:
    return [json.loads(line) for line in text.splitlines() if line.startswith("{")]


def test_request_id_generated_supplied_and_invalid(client, capfd) -> None:
    generated = client.get("/health").headers["X-Request-ID"]
    assert len(generated) == 32

    supplied = client.get("/health", headers={"X-Request-ID": "lab-trace-101"})
    assert supplied.headers["X-Request-ID"] == "lab-trace-101"

    invalid = client.get("/health", headers={"X-Request-ID": "bad id!"})
    assert invalid.headers["X-Request-ID"] != "bad id!"
    assert "bad id" not in capfd.readouterr().out


def test_offline_workflow_events_share_request_id(client, capfd) -> None:
    assert client.post("/devices", json=DEVICE).status_code == 201
    capfd.readouterr()
    headers = {"X-Request-ID": "lab-trace-201"}
    for _ in range(2):
        response = client.patch(
            "/devices/RTR-201/status", json={"status": "offline"}, headers=headers
        )
        assert response.headers["X-Request-ID"] == "lab-trace-201"

    events = [e for e in json_events(capfd.readouterr().out) if e.get("request_id") == "lab-trace-201"]
    names = [e["event"] for e in events]
    assert names.count("device_status_changed") == 1
    assert names.count("offline_alert_created") == 1
    assert names.count("request_completed") == 2
    for event in events:
        assert event["level"] == "info"
        assert "timestamp" in event
    assert len(client.get("/alerts").json()) == 1


def test_not_found_logs_one_warning_and_completion(client, capfd) -> None:
    response = client.get("/devices/unknown-404", headers={"X-Request-ID": "lab-trace-301"})
    assert response.status_code == 404
    events = [e for e in json_events(capfd.readouterr().out) if e.get("request_id") == "lab-trace-301"]
    warnings = [e for e in events if e["level"] == "warning"]
    assert len(warnings) == 1
    assert warnings[0]["event"] == "device_not_found"
    assert warnings[0]["device_id"] == "unknown-404"
    completed = [e for e in events if e["event"] == "request_completed"]
    assert len(completed) == 1
    assert completed[0]["status_code"] == 404
    assert completed[0]["path"] == "/devices/{device_id}"
    assert "duration_ms" in completed[0]


def test_unexpected_error_logs_error_once(client, monkeypatch, capfd) -> None:
    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr("app.services.device_service.DeviceService.list", boom)
    with TestClient(app, raise_server_exceptions=False, headers=client.headers) as failing:
        response = failing.get("/devices", headers={"X-Request-ID": "lab-trace-500"})
    assert response.status_code == 500
    events = [e for e in json_events(capfd.readouterr().out) if e.get("request_id") == "lab-trace-500"]
    errors = [e for e in events if e["level"] == "error"]
    assert len(errors) == 1
    assert errors[0]["error_type"] == "RuntimeError"
    assert "Traceback" in errors[0]["exception"]
    completed = [e for e in events if e["event"] == "request_completed"]
    assert len(completed) == 1
    assert completed[0]["status_code"] == 500


def test_redaction_masks_fake_token_in_rendered_json(capfd) -> None:
    configure_logging()
    structlog.get_logger("app.demo").info(
        "demo_event", token="DEMO-DO-NOT-USE", Password="DEMO-DO-NOT-USE", device_id="RTR-TEST"
    )
    out = capfd.readouterr().out
    assert "DEMO-DO-NOT-USE" not in out
    event = json_events(out)[0]
    assert event["token"] == "***"
    assert event["Password"] == "***"
    assert event["device_id"] == "RTR-TEST"


def test_redact_processor_leaves_safe_fields() -> None:
    result = redact_sensitive(None, "info", {"Authorization": "x", "device_id": "RTR-1"})
    assert result == {"Authorization": "***", "device_id": "RTR-1"}
