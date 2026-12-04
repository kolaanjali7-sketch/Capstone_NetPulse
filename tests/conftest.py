import pytest
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

import app.db.database as database_module
import app.main as main_module
from app.db.database import Base
from app.db.models import UserRow
from app.security import create_access_token


@pytest.fixture
def database(tmp_path, monkeypatch):
    url = URL.create("sqlite", database=str(tmp_path / "test.db"))
    engine = create_engine(url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine)
    monkeypatch.setattr(database_module, "SessionLocal", factory)
    monkeypatch.setattr(main_module, "engine", engine)
    yield factory
    engine.dispose()


@pytest.fixture
def admin_token(database):
    with database.begin() as session:
        user = UserRow(username="test-admin", hashed_password="unused", role="admin")
        session.add(user)
        session.flush()
        token = create_access_token(user.id, user.created_at)
    return token
