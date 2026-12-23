import asyncio
import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import cache
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from app.config import settings
from app.models import UserRole

# Argon2id with the library's recommended parameters; the salt is stored inside the hash.
_password_hasher = PasswordHash.recommended()
_JWT_ALGORITHM = "HS256"


async def hash_password(password: str) -> str:
    # Hashing is deliberately slow (CPU-bound); run it in a thread so the event loop stays free.
    return await asyncio.to_thread(_password_hasher.hash, password)


async def verify_password(password: str, password_hash: str) -> bool:
    return await asyncio.to_thread(_password_hasher.verify, password, password_hash)


async def verify_password_for_unknown_user(password: str) -> None:
    """Spend the same time as a real check, so response time can't reveal unknown emails."""
    await verify_password(password, _dummy_hash())


@cache
def _dummy_hash() -> str:
    return _password_hasher.hash(secrets.token_urlsafe(16))


@dataclass(frozen=True)
class AccessClaims:
    user_id: UUID
    org_id: UUID
    role: UserRole


def create_access_token(user_id: UUID, org_id: UUID, role: UserRole) -> str:
    claims = {
        "sub": str(user_id),
        "org_id": str(org_id),
        "role": role.value,
        "exp": datetime.now(UTC) + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm=_JWT_ALGORITHM)


def decode_access_token(token: str) -> AccessClaims | None:
    """The token's claims, or None if it is invalid, expired or incomplete."""
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[_JWT_ALGORITHM],
            options={"require": ["sub", "org_id", "role", "exp"]},
        )
        return AccessClaims(
            user_id=UUID(claims["sub"]),
            org_id=UUID(claims["org_id"]),
            role=UserRole(claims["role"]),
        )
    except jwt.InvalidTokenError, ValueError:
        return None


def new_refresh_token() -> tuple[str, str]:
    """A new refresh token and its hash: the client gets the token, the database the hash."""
    token = secrets.token_urlsafe(32)
    return token, hash_refresh_token(token)


def hash_refresh_token(token: str) -> str:
    # The token is 256 random bits, so a fast hash is enough (unlike human-chosen passwords).
    return hashlib.sha256(token.encode()).hexdigest()
