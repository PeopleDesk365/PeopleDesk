from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy import select

from app.models import Role, User, UserRole
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    # users is outside RLS: get_all returns users from every org. Never expose it to clients.
    model = User
    soft_delete_values: ClassVar[dict[str, Any]] = {"is_active": False}

    async def create(  # type: ignore[override]  # narrower, typed signature on purpose
        self, *, org_id: UUID, email: str, password_hash: str, role: UserRole
    ) -> User:
        assigned_role = (
            await self.session.scalars(select(Role).where(Role.name == role.value))
        ).one()
        return await super().create(
            org_id=org_id, email=email, password_hash=password_hash, assigned_role=assigned_role
        )

    async def get_by_email(self, email: str) -> User | None:
        """Exact match: emails are stored lowercased, so pass a lowercased email."""
        return await self.session.scalar(select(User).where(User.email == email))
