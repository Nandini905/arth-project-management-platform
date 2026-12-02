from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from app.core.config import get_settings

hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return hasher.hash(password)


def verify_password(password: str, encoded: str) -> bool:
    try:
        return hasher.verify(encoded, password)
    except VerificationError:
        return False


def issue_token(user_id: int, session_id: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(user_id), "sid": session_id, "iat": now,
         "exp": now + timedelta(minutes=settings.access_token_expire_minutes)},
        settings.secret_key.get_secret_value(), algorithm="HS256",
    )


def decode_token(token: str) -> tuple[int, str]:
    claims = jwt.decode(
        token, get_settings().secret_key.get_secret_value(),
        algorithms=["HS256"], options={"require": ["sub", "sid", "iat", "exp"]},
    )
    return int(claims["sub"]), str(claims["sid"])
