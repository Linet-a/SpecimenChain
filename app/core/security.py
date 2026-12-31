from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

import jwt
from pwdlib import PasswordHash

_password_hasher = PasswordHash.recommended()


class InvalidTokenError(Exception):
    """Raised when a bearer token is invalid, expired, or malformed."""


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2id hash."""
    return _password_hasher.verify(plain_password, password_hash)


def _require_secret(secret_key: str) -> str:
    if not secret_key:
        raise RuntimeError(
            "SPECIMEN_CHAIN_JWT_SECRET_KEY must be set before issuing or validating tokens."
        )
    return secret_key


def create_access_token(
    *,
    user_id: UUID,
    organisation_id: UUID,
    secret_key: str,
    algorithm: str = "HS256",
    expires_minutes: int = 30,
) -> tuple[str, int]:
    """
    Create a signed JWT access token.

    Returns ``(encoded_token, expires_in_seconds)``.
    """
    key = _require_secret(secret_key)
    now = datetime.now(timezone.utc)
    expires_in = expires_minutes * 60
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "org_id": str(organisation_id),
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_in)).timestamp()),
    }
    token = jwt.encode(payload, key, algorithm=algorithm)
    return token, expires_in


def decode_access_token(
    token: str,
    *,
    secret_key: str,
    algorithm: str = "HS256",
) -> dict[str, Any]:
    """Decode and validate a JWT access token, returning its claims."""
    key = _require_secret(secret_key)
    try:
        payload = jwt.decode(token, key, algorithms=[algorithm])
    except jwt.PyJWTError as exc:
        raise InvalidTokenError("Invalid or expired access token.") from exc

    if payload.get("type") != "access" or "sub" not in payload or "org_id" not in payload:
        raise InvalidTokenError("Invalid access token claims.")

    return payload
