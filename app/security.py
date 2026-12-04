from datetime import datetime, timedelta, timezone

import jwt
from argon2.exceptions import InvalidHashError, VerificationError
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from app.config import ACCESS_TOKEN_MINUTES, JWT_ALGORITHM, JWT_SECRET_KEY

password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("dummy-password-not-a-user")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return password_hash.verify(password, hashed_password)
    except (UnknownHashError, InvalidHashError, VerificationError, ValueError):
        return False


def create_access_token(user_id: int, created_at: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(user_id), "user_created_at": created_at,
         "iat": now, "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES)},
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )


def token_identity(token: str) -> tuple[int, str]:
    payload = jwt.decode(
        token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM],
        options={"require": ["sub", "iat", "exp", "user_created_at"]},
    )
    subject = payload["sub"]
    if not isinstance(subject, str) or not subject.isascii() or not subject.isdecimal():
        raise jwt.InvalidTokenError("Invalid subject")
    try:
        user_id = int(subject)
    except ValueError as exc:
        raise jwt.InvalidTokenError("Invalid subject") from exc
    if user_id < 1:
        raise jwt.InvalidTokenError("Invalid subject")
    created_at = payload["user_created_at"]
    if not isinstance(created_at, str) or not created_at:
        raise jwt.InvalidTokenError("Invalid user identity")
    return user_id, created_at
