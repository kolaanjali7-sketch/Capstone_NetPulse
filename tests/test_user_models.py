from datetime import timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow, UserRow
from app.schemas import LoginRequest, TokenResponse, UserResponse


def test_user_uniqueness_role_and_utc_timestamp(database):
    with database.begin() as session:
        session.add(UserRow(username="alice", hashed_password="hash", role="admin"))

    with database() as session:
        user = session.query(UserRow).filter_by(username="alice").one()
        profile = UserResponse.model_validate(user)
        assert profile.is_active is True
        assert profile.created_at.utcoffset() == timezone.utc.utcoffset(None)

    with pytest.raises(IntegrityError), database.begin() as session:
        session.add(UserRow(username="alice", hashed_password="other", role="viewer"))

    with pytest.raises(IntegrityError), database.begin() as session:
        session.add(UserRow(username="bob", hashed_password="hash", role="owner"))


def test_auth_schemas_do_not_expose_password_hash(database):
    with database.begin() as session:
        user = UserRow(username="alice", hashed_password="private-hash", role="viewer")
        session.add(user)
        session.flush()
        profile = UserResponse.model_validate(user)

    assert set(profile.model_dump()) == {"id", "username", "role", "is_active", "created_at"}
    assert "private-hash" not in profile.model_dump_json()
    login = LoginRequest(username="alice", password="private-password")
    assert "private-password" not in repr(login)
    assert "private-password" not in login.model_dump_json()
    assert TokenResponse(access_token="example").model_dump() == {
        "access_token": "example", "token_type": "bearer",
    }


def test_create_all_preserves_existing_devices_and_alerts(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'existing.db'}")
    Base.metadata.create_all(bind=engine, tables=[DeviceRow.__table__, AlertRow.__table__])
    with Session(engine) as session, session.begin():
        session.add(DeviceRow(
            device_id="RTR-1", name="Router", device_type="router",
            ip_address="192.0.2.1", status="offline",
        ))
        session.add(AlertRow(
            device_id="RTR-1", message="Offline", timestamp="2026-01-01T00:00:00+00:00",
        ))

    Base.metadata.create_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    with Session(engine) as session:
        assert session.query(DeviceRow).one().name == "Router"
        assert session.query(AlertRow).one().message == "Offline"
        assert session.query(UserRow).count() == 0
    engine.dispose()
