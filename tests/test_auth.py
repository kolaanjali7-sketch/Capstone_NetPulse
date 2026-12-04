from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.config import JWT_ALGORITHM, JWT_SECRET_KEY
from app.db.models import UserRow
from app.main import app
from app.security import create_access_token, hash_password
from scripts.seed_users import seed_users


@pytest.fixture
def accounts(database):
    with database.begin() as session:
        admin = UserRow(username="admin", hashed_password=hash_password("admin-test-password"), role="admin")
        viewer = UserRow(username="viewer", hashed_password=hash_password("viewer-test-password"), role="viewer")
        session.add_all([admin, viewer])
        session.flush()
        return admin.id, viewer.id


def test_login_profile_and_permissions(database, accounts, capfd):
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/docs").status_code == 200
        for name, password in [("admin", "wrong-password"), ("unknown", "wrong-password")]:
            response = client.post("/auth/login", json={"username": name, "password": password})
            assert response.status_code == 401
            assert response.headers["www-authenticate"] == "Bearer"
        invalid = client.post("/auth/login", json={"username": "admin", "password": ["password-must-not-appear"]})
        assert invalid.status_code == 422
        assert "password-must-not-appear" not in invalid.text
        tokens = {}
        for name in ("admin", "viewer"):
            response = client.post("/auth/login", json={"username": name, "password": f"{name}-test-password"})
            assert response.status_code == 200
            tokens[name] = response.json()["access_token"]
            profile = client.get("/auth/me", headers={"Authorization": f"Bearer {tokens[name]}"}).json()
            assert profile["username"] == name
            assert profile["role"] == name
            assert "hashed_password" not in profile
        device = {"device_id": "test", "name": "Test", "device_type": "router", "ip_address": "192.0.2.1"}
        viewer_headers = {"Authorization": f"Bearer {tokens['viewer']}"}
        admin_headers = {"Authorization": f"Bearer {tokens['admin']}"}
        for path in ("/devices", "/devices/summary", "/alerts", "/analytics/devices"):
            assert client.get(path, headers=viewer_headers).status_code == 200
        assert client.post("/devices", json=device, headers=viewer_headers).status_code == 403
        assert client.post("/devices", json=device, headers=admin_headers).status_code == 201
        assert client.get("/devices/test/probe", headers=viewer_headers).status_code == 200
        assert client.patch("/devices/test/status", json={"status": "offline"}, headers=viewer_headers).status_code == 403
        assert client.patch("/devices/test/status", json={"status": "offline"}, headers=admin_headers).status_code == 200
        assert client.post("/devices", json={**device, "device_id": " "}, headers=admin_headers).status_code == 422
        with database.begin() as session:
            session.get(UserRow, accounts[0]).role = "viewer"
        assert client.post("/devices", json=device, headers=admin_headers).status_code == 403
    logs = capfd.readouterr().out
    assert "wrong-password" not in logs
    assert "admin-test-password" not in logs
    assert tokens["admin"] not in logs


def test_missing_invalid_expired_tampered_inactive_and_deleted(database, accounts):
    now = datetime.now(timezone.utc)
    with database() as session:
        created_at = session.get(UserRow, accounts[0]).created_at
        token = create_access_token(accounts[0], created_at)
    expired = jwt.encode({"sub": str(accounts[0]), "user_created_at": created_at, "iat": now - timedelta(hours=1), "exp": now - timedelta(minutes=1)}, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    bad_signature = jwt.encode({"sub": str(accounts[0]), "user_created_at": created_at, "iat": now, "exp": now + timedelta(minutes=1)}, "another-key-that-is-at-least-32-characters", algorithm=JWT_ALGORITHM)
    with TestClient(app) as client:
        for value in (None, "not-a-token", expired, bad_signature):
            headers = {} if value is None else {"Authorization": f"Bearer {value}"}
            response = client.get("/devices", headers=headers)
            assert response.status_code == 401
            assert response.headers["www-authenticate"] == "Bearer"
        with database.begin() as session:
            session.get(UserRow, accounts[0]).is_active = False
        assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
        with database.begin() as session:
            session.delete(session.get(UserRow, accounts[0]))
        assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
        with database.begin() as session:
            session.add(UserRow(id=accounts[0], username="replacement", hashed_password="hash", role="admin"))
        assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_cors_and_security_headers(database):
    with TestClient(app) as client:
        for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
            response = client.options("/devices", headers={
                "Origin": origin, "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type",
            })
            assert response.status_code == 200
            assert response.headers["access-control-allow-origin"] == origin
            assert response.headers["x-content-type-options"] == "nosniff"
            assert response.headers["x-frame-options"] == "DENY"
            assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
        response = client.options("/devices", headers={"Origin": "https://untrusted.example", "Access-Control-Request-Method": "GET"})
        assert "access-control-allow-origin" not in response.headers


def test_invalid_hash_and_inactive_login_fail_safely(database, accounts):
    with database.begin() as session:
        session.get(UserRow, accounts[0]).hashed_password = "$argon2id$malformed"
        session.get(UserRow, accounts[1]).is_active = False
    with TestClient(app) as client:
        for username, password in (("admin", "admin-test-password"), ("viewer", "viewer-test-password")):
            response = client.post("/auth/login", json={"username": username, "password": password})
            assert response.status_code == 401
            assert response.json() == {"detail": "Invalid credentials"}


def test_seed_idempotency(database):
    assert seed_users(database, "long-admin-password", "long-viewer-password") == ["admin", "viewer"]
    with database() as session:
        before = [(u.username, u.hashed_password, u.role) for u in session.query(UserRow).order_by(UserRow.id)]
    assert seed_users(database, "different-admin-password", "different-viewer-password") == []
    with database() as session:
        assert [(u.username, u.hashed_password, u.role) for u in session.query(UserRow).order_by(UserRow.id)] == before
    with pytest.raises(ValueError):
        seed_users(database, "short", "long-viewer-password")
