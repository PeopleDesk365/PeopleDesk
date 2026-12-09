from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User, UserRole
from app.repositories.org import OrgRepository
from app.repositories.user import UserRepository
from app.schemas.auth import SignupRequest
from app.security import hash_password


class EmailTaken(Exception):
    """The email is already used by a user in some org (emails are unique across orgs)."""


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
