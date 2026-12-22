from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2.exceptions import InvalidHashError, VerificationError
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from app.config import settings

password_hash = PasswordHash.recommended()
ALGORITHM = "HS256"
TOKEN_ISSUER = "remit-api"


def validate_password(password: str) -> None:
    if not isinstance(password, str):
        raise TypeError("Password must be a string.")
    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")
    if len(password) > 128:
        raise ValueError("Password must not exceed 128 characters.")


def hash_password(password: str) -> str:
    validate_password(password)
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    if not isinstance(password, str) or not isinstance(hashed_password, str):
        return False
    if not password or len(password) > 128 or not hashed_password:
        return False
    try:
        return password_hash.verify(password, hashed_password)
    except (InvalidHashError, VerificationError, ValueError):
        return False


def create_access_token(
    subject: str,
    expires_delta: timedelta | None = None,
    token_type: str = "access",
) -> str:
    if not isinstance(subject, str) or not subject.strip():
        raise ValueError("A valid token subject is required.")
    if token_type not in {"access", "admin_access"}:
        raise ValueError("Invalid token type.")
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    if expires_delta.total_seconds() <= 0:
        raise ValueError("Token expiration must be in the future.")
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + expires_delta,
        "iss": TOKEN_ISSUER,
        "type": token_type,
    }
    return jwt.encode(
        payload,
        settings.SECRET_KEY.get_secret_value(),
        algorithm=ALGORITHM,
    )


def decode_access_token(
    token: str,
    expected_type: str = "access",
) -> dict[str, Any]:
    if not isinstance(token, str) or not token or len(token) > 8192:
        raise InvalidTokenError("Access token is missing or invalid.")
    if expected_type not in {"access", "admin_access"}:
        raise InvalidTokenError("Invalid expected token type.")
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY.get_secret_value(),
            algorithms=[ALGORITHM],
            issuer=TOKEN_ISSUER,
            options={
                "require": ["exp", "iat", "sub", "iss", "type"],
                "verify_signature": True,
                "verify_exp": True,
                "verify_iat": True,
                "verify_iss": True,
            },
        )
    except InvalidTokenError:
        raise
    except (TypeError, ValueError) as exc:
        raise InvalidTokenError("Invalid access token.") from exc
    if payload.get("type") != expected_type:
        raise InvalidTokenError("Invalid token type.")
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject.strip():
        raise InvalidTokenError("Invalid token subject.")
    return payload
