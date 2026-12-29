from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Role, UserRole


async def test_seeded_roles_match_user_roles(session: AsyncSession) -> None:
    roles = (await session.scalars(select(Role))).all()

    assert sorted(role.name for role in roles) == sorted(role.value for role in UserRole)
    assert len({role.id for role in roles}) == len(UserRole)
