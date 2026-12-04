"""Create the local demo accounts without changing existing users."""

from dotenv import dotenv_values
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.config import ENV_FILE
from app.db.database import Base, SessionLocal, engine
from app.db.models import UserRow
from app.security import hash_password


def seed_users(factory: sessionmaker, admin_password: str, viewer_password: str) -> list[str]:
    if len(admin_password) < 12 or len(viewer_password) < 12:
        raise ValueError("Both demo passwords must be at least 12 characters")
    inserted = []
    with factory.begin() as session:
        for username, role, password in (
            ("admin", "admin", admin_password),
            ("viewer", "viewer", viewer_password),
        ):
            if session.scalar(select(UserRow).where(UserRow.username == username)) is None:
                session.add(UserRow(
                    username=username, role=role, hashed_password=hash_password(password),
                ))
                inserted.append(username)
    return inserted


def main() -> None:
    values = dotenv_values(ENV_FILE)
    admin_password = values.get("DEMO_ADMIN_PASSWORD") or ""
    viewer_password = values.get("DEMO_VIEWER_PASSWORD") or ""
    if len(admin_password) < 12 or len(viewer_password) < 12:
        raise SystemExit("Set both demo passwords in the local .env (at least 12 characters each).")
    Base.metadata.create_all(bind=engine)
    inserted = seed_users(SessionLocal, admin_password, viewer_password)
    for username in ("admin", "viewer"):
        print(f"{username}: {'created' if username in inserted else 'already exists; unchanged'}")


if __name__ == "__main__":
    main()
