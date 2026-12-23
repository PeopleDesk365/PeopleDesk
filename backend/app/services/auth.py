from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import OrgStatus, User, UserRole
from app.repositories.authentication import AuthenticationRepository
from app.repositories.org import OrgRepository
from app.repositories.user import UserRepository
from app.schemas.auth import LoginRequest, SignupRequest, TokenResponse
from app.security import (
    create_access_token,
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    verify_password,
    verify_password_for_unknown_user,
)


class EmailTaken(Exception):
    """The email is already used by a user in some org (emails are unique across orgs)."""


class InvalidCredentials(Exception):
    """Any login failure. One exception, so the response never says which check failed."""


class InvalidRefreshToken(Exception):
    """Any refresh failure: unknown, expired or already used token, or account disabled."""


async def signup(session: AsyncSession, data: SignupRequest) -> User:
    """Create a new org and its owner user in one transaction."""
    # Hash before touching the database, so no transaction stays open during the slow hash.
    password_hash = await hash_password(data.password.get_secret_value())
    try:
        org = await OrgRepository(session).create(name=data.org_name)
        user = await UserRepository(session).create(
            org_id=org.id,
            email=data.email,
            password_hash=password_hash,
            role=UserRole.OWNER,
        )
        await session.commit()
    except IntegrityError as exc:
        # Rely on the unique constraint rather than checking first: stays correct when
        # two signups with the same email race.
        await session.rollback()
        if "uq_users_email" in str(exc.orig):
            raise EmailTaken from exc
        raise
    return user


async def login(session: AsyncSession, data: LoginRequest) -> TokenResponse:
    password = data.password.get_secret_value()
    user = await UserRepository(session).get_by_email(data.email)
    if user is None:
        await verify_password_for_unknown_user(password)  # same timing as a real check
        raise InvalidCredentials
    if not await verify_password(password, user.password_hash):
        raise InvalidCredentials
    # Checked after the password, so only the account holder can learn it is disabled.
    if not await _can_sign_in(session, user):
        raise InvalidCredentials
    user.last_login_at = datetime.now(UTC)
    tokens = await _issue_tokens(session, user)
    await session.commit()
    return tokens


async def refresh(session: AsyncSession, refresh_token: str) -> TokenResponse:
    """Swap a refresh token for a new pair; the old one stops working."""
    user_id = await AuthenticationRepository(session).consume(hash_refresh_token(refresh_token))
    user = await UserRepository(session).get(user_id) if user_id else None
    if user is None or not await _can_sign_in(session, user):
        # Commit anyway: the consumed (or expired) session row stays deleted.
        await session.commit()
        raise InvalidRefreshToken
    tokens = await _issue_tokens(session, user)
    await session.commit()
    return tokens


async def logout(session: AsyncSession, refresh_token: str) -> None:
    """Ends that session. Succeeds even for an unknown token, so it reveals nothing."""
    await AuthenticationRepository(session).delete_by_hash(hash_refresh_token(refresh_token))
    await session.commit()


async def _can_sign_in(session: AsyncSession, user: User) -> bool:
    if not user.is_active:
        return False
    org = await OrgRepository(session).get(user.org_id)
    return org is not None and org.status == OrgStatus.ACTIVE


async def _issue_tokens(session: AsyncSession, user: User) -> TokenResponse:
    refresh_token, token_hash = new_refresh_token()
    await AuthenticationRepository(session).create(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_days),
    )
    return TokenResponse(
        access_token=create_access_token(user.id, user.org_id, user.role),
        refresh_token=refresh_token,
    )
