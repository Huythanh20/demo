from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

import bcrypt
from jose import jwt

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def _create_token(secret_key: str, token_type: str, subject: str, expires_delta: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
        "jti": str(uuid4()),
    }
    return jwt.encode(payload, secret_key, algorithm=ALGORITHM)


def create_access_token(secret_key: str, subject: str, expires_delta: timedelta) -> str:
    return _create_token(secret_key, "access", subject, expires_delta)


def create_refresh_token(secret_key: str, subject: str, expires_delta: timedelta) -> str:
    return _create_token(secret_key, "refresh", subject, expires_delta)


def create_token(secret_key: str, token_type: str, subject: str, expires_delta: timedelta) -> str:
    return _create_token(secret_key, token_type, subject, expires_delta)


def decode_token(token: str, secret_key: str) -> dict[str, Any]:
    return jwt.decode(token, secret_key, algorithms=[ALGORITHM])
