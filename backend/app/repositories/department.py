from uuid import UUID

from app.models import Department
from app.repositories.base import BaseRepository


class DepartmentRepository(BaseRepository[Department]):
    model = Department
    search_fields = ("name",)

    async def delete(self, obj_id: UUID) -> Department | None:
        """Hard delete: departments are the only table with DELETE granted to peopledesk_app."""
        obj = await self.get(obj_id)
        if obj is None:
            return None
        await self.session.delete(obj)
        await self.session.flush()
        return obj
