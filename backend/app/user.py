
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select
from app.models import OrgStatus, User, UserRole
from app.repositories.org import OrgRepository
from app.repositories.user import UserRepository
from app.schemas.user import CreateUserRequest
from app.security import AccessClaims, hash_password


class EmailAlreadyExists(Exception):
    """Email is already registered in PeopleDesk."""


class UserCreationForbidden(Exception):
    """The current user is not allowed to create this account."""


async def create_user(
    session: AsyncSession,
    claims: AccessClaims,
    data: CreateUserRequest,
) -> User:

    # Step 1: Validate role from access token.
    if claims.role not in (UserRole.OWNER, UserRole.HR_ADMIN):
        raise UserCreationForbidden

    # Step 2: Validate requested role.
    if claims.role == UserRole.OWNER:
        allowed_roles = (
            UserRole.HR_ADMIN,
            UserRole.EMPLOYEE,
        )
    else:
        allowed_roles = (UserRole.EMPLOYEE,)

    if data.role not in allowed_roles:
        raise UserCreationForbidden

    # Step 3: Hash password using existing security utility.
    # Do this before opening a database transaction.
    password_hash = await hash_password(
        data.password.get_secret_value()
    )

    user_repo = UserRepository(session)

    # Step 4: Verify the creator still exists and is active.
    creator = await user_repo.get(claims.user_id)

    if (
        creator is None
        or creator.org_id != claims.org_id
        or not creator.is_active
        or creator.role != claims.role
    ):
        raise UserCreationForbidden

    # Step 5: Verify organization is active.
    org = await OrgRepository(session).get(claims.org_id)

    if org is None or org.status != OrgStatus.ACTIVE:
        raise UserCreationForbidden

    # Step 6: Check globally unique email.
    existing_user = await user_repo.get_by_email(data.email)

    if existing_user is not None:
        raise EmailAlreadyExists

    # Step 7: Create user.
    try:
        new_user = await user_repo.create(
            org_id=claims.org_id,
            email=data.email,
            password_hash=password_hash,
            role=data.role,
        )

        # Step 8: Commit transaction.
        await session.commit()

    except IntegrityError as exc:
        await session.rollback()

        # Handle duplicate email if two requests race.
        if "uq_users_email" in str(exc.orig):
            raise EmailAlreadyExists from None

        raise

    return new_user


class UserListingForbidden(Exception):
    """The current user is not allowed to list users."""


async def get_users(
    session: AsyncSession,
    claims: AccessClaims,
    *,
    limit: int = 50,
    offset: int = 0,
    q: str | None = None,
    role: UserRole | None = None,
    is_active: bool | None = None,
) -> tuple[list[User], int]:

    # 1. Only Owner and HR Admin can list users.
    if claims.role not in (UserRole.OWNER, UserRole.HR_ADMIN):
        raise UserListingForbidden

    user_repo = UserRepository(session)

    # 2. Verify the logged-in user is still active.
    creator = await user_repo.get(claims.user_id)

    if (
        creator is None
        or creator.org_id != claims.org_id
        or not creator.is_active
        or creator.role != claims.role
    ):
        raise UserListingForbidden

    # 3. Verify organization is active.
    org = await OrgRepository(session).get(claims.org_id)

    if org is None or org.status != OrgStatus.ACTIVE:
        raise UserListingForbidden

    # 4. Always restrict results to the authenticated organization.
    filters = [User.org_id == claims.org_id]

    # 5. Search by email.
    if q and q.strip():
        filters.append(
            User.email.icontains(q.strip(), autoescape=True)
        )

    # 6. Filter by role.
    if role is not None:
        filters.append(User.role == role)

    # 7. Filter by active status.
    if is_active is not None:
        filters.append(User.is_active == is_active)

    # 8. Count matching users.
    count_stmt = (
        select(func.count())
        .select_from(User)
        .where(*filters)
    )

    total = await session.scalar(count_stmt) or 0

    # 9. Fetch paginated users.
    stmt = (
        select(User)
        .where(*filters)
        .order_by(User.created_at.desc(), User.id.desc())
        .limit(limit)
        .offset(offset)
    )

    result = await session.execute(stmt)

    users = list(result.scalars().all())

    return users, total


class UserNotFound(Exception):
    """User does not exist in the current organization."""


class UserViewingForbidden(Exception):
    """The current user is not allowed to view user details."""


async def get_user_by_id(
    session: AsyncSession,
    claims: AccessClaims,
    user_id: UUID,
) -> User:

    # 1. Only Owner and HR Admin can view user details.
    if claims.role not in (UserRole.OWNER, UserRole.HR_ADMIN):
        raise UserViewingForbidden

    user_repo = UserRepository(session)

    # 2. Verify the logged-in user is still active.
    creator = await user_repo.get(claims.user_id)

    if (
        creator is None
        or creator.org_id != claims.org_id
        or not creator.is_active
        or creator.role != claims.role
    ):
        raise UserViewingForbidden

    # 3. Verify organization is active.
    org = await OrgRepository(session).get(claims.org_id)

    if org is None or org.status != OrgStatus.ACTIVE:
        raise UserViewingForbidden

    # 4. Fetch requested user.
    requested_user = await user_repo.get(user_id)

    # 5. Do not expose users from other organizations.
    if (
        requested_user is None
        or requested_user.org_id != claims.org_id
    ):
        raise UserNotFound

    return requested_user
