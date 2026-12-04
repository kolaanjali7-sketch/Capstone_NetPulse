import os
import secrets
from pathlib import Path

from dotenv import dotenv_values, set_key

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 30
CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]


def signing_key() -> str:
    key = os.environ.get("JWT_SECRET_KEY") or dotenv_values(ENV_FILE).get("JWT_SECRET_KEY")
    if not key:
        key = secrets.token_urlsafe(48)
        ENV_FILE.touch(exist_ok=True)
        set_key(str(ENV_FILE), "JWT_SECRET_KEY", key)
    if len(key) < 32:
        raise RuntimeError("JWT_SECRET_KEY must contain at least 32 characters")
    return key


JWT_SECRET_KEY = signing_key()
