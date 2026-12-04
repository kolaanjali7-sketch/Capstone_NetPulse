from fastapi.testclient import TestClient

from app.db.models import AlertRow, DeviceRow
from app.main import app
from app.repositories.analytics_repository import get_device_analytics


def test_empty_analytics(database):
    with database() as session:
        result = get_device_analytics(session)
    assert result.model_dump() == {
        "total_devices": 0, "online_count": 0, "offline_count": 0,
        "by_type": [], "by_status": {}, "total_alerts": 0,
        "alerts_per_device": [], "repeated_alert_devices": [], "latest_alerts": [],
    }


def test_analytics_groups_joins_and_latest(database, admin_token):
    with database.begin() as session:
        session.add_all([
            DeviceRow(device_id="r", name="Router", device_type="router", ip_address="10.0.0.1", status="online"),
            DeviceRow(device_id="s", name="Switch", device_type="switch", ip_address="10.0.0.2", status="offline"),
            DeviceRow(device_id="t", name="Router 2", device_type="router", ip_address="10.0.0.3", status="offline"),
            AlertRow(device_id="r", message="old", timestamp="2025-01-01T00:00:00+00:00"),
            AlertRow(device_id="r", message="new", timestamp="2025-01-02T00:00:00+00:00"),
            AlertRow(device_id="r", message="tie", timestamp="2025-01-02T00:00:00+00:00"),
            AlertRow(device_id="s", message="switch", timestamp="2025-01-01T00:00:00+00:00"),
            AlertRow(device_id="missing", message="orphan", timestamp="2025-01-03T00:00:00+00:00"),
        ])
    with TestClient(app, headers={"Authorization": f"Bearer {admin_token}"}) as client:
        response = client.get("/analytics/devices", headers={"X-Request-ID": "analytics-test"})
        assert response.status_code == 200
        assert response.headers["X-Request-ID"] == "analytics-test"
        result = response.json()
    assert (result["total_devices"], result["online_count"], result["offline_count"]) == (3, 1, 2)
    assert result["by_type"] == [
        {"device_type": "router", "total": 2, "online": 1, "offline": 1},
        {"device_type": "switch", "total": 1, "online": 0, "offline": 1},
    ]
    assert result["by_status"] == {"offline": 2, "online": 1}
    assert result["total_alerts"] == 5
    assert [row["alert_count"] for row in result["alerts_per_device"]] == [3, 1, 0]
    assert result["repeated_alert_devices"] == [{"device_id": "r", "name": "Router", "alert_count": 3}]
    assert [(row["device_id"], row["message"]) for row in result["latest_alerts"]] == [
        ("r", "tie"), ("s", "switch")
    ]
    with database() as session:
        assert len(session.query(AlertRow).all()) == 5
