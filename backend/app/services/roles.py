from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Role, UserRole
from app.permissions import can_assign_role


async def list_assignable_roles(session: AsyncSession, actor: UserRole) -> list[Role]:
    allowed = [role.value for role in UserRole if can_assign_role(actor, role)]
    if not allowed:
        return []
    stmt = select(Role).where(Role.name.in_(allowed)).order_by(Role.name)
    return list(await session.scalars(stmt))
