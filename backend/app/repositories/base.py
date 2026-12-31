from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import Base


class BaseRepository[ModelT: Base]:
    """Basic CRUD for one model. Subclasses set `model` and, optionally, the class vars below.

    No org filtering here: RLS tables are scoped by Postgres; tables outside RLS
    (orgs, users) must not expose get_all to clients.
    """

    model: type[ModelT]
    # Columns searched by get_all(q=...): case-insensitive "contains", combined with OR.
    search_fields: ClassVar[tuple[str, ...]] = ()
    # Values that mark a row as deleted, e.g. {"is_active": False}. Empty = delete not supported.
    soft_delete_values: ClassVar[dict[str, Any]] = {}

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, **values: Any) -> ModelT:
        obj = self.model(**values)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def get(self, obj_id: UUID) -> ModelT | None:
        return await self.session.get(self.model, obj_id)

    async def get_all(
        self, *, q: str | None = None, limit: int = 50, offset: int = 0
    ) -> list[ModelT]:
        stmt = select(self.model).order_by(self.model.created_at).limit(limit).offset(offset)
        if q and self.search_fields:
            # autoescape: a literal % or _ in q is matched as text, not as a wildcard.
            stmt = stmt.where(
                or_(
                    *(
                        getattr(self.model, field).icontains(q, autoescape=True)
                        for field in self.search_fields
                    )
                )
            )
        result = await self.session.execute(stmt)
        return list(result.scalars())

    async def update(self, obj_id: UUID, **values: Any) -> ModelT | None:
        """Patch: only the given fields change. Returns None if the row doesn't exist."""
        obj = await self.get(obj_id)
        if obj is None:
            return None
        for field, value in values.items():
            setattr(obj, field, value)
        await self.session.flush()
        await self.session.refresh(obj)
        return obj

    async def delete(self, obj_id: UUID) -> ModelT | None:
        """Soft delete: applies soft_delete_values. Returns None if the row doesn't exist."""
        if not self.soft_delete_values:
            raise NotImplementedError(f"{self.model.__name__} has no soft delete configured")
        return await self.update(obj_id, **self.soft_delete_values)
