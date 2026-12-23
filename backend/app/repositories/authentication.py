from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete

from app.models import Authentication
from app.repositories.base import BaseRepository


class AuthenticationRepository(BaseRepository[Authentication]):
    # authentication is outside RLS: get_all returns every org's sessions. Never expose it.
    # No soft delete: rows are only ever hard-deleted (refresh and logout).
    model = Authentication

    async def create(  # type: ignore[override]  # narrower, typed signature on purpose
        self, *, user_id: UUID, token_hash: str, expires_at: datetime
    ) -> Authentication:
        return await super().create(user_id=user_id, token_hash=token_hash, expires_at=expires_at)

    async def consume(self, token_hash: str) -> UUID | None:
        """Delete the session and return its user_id, or None if missing or expired.

        One DELETE ... RETURNING: of two refreshes racing with the same token, only one
        gets the row back. An expired row is deleted too.
        """
        result = await self.session.execute(
            delete(Authentication)
            .where(Authentication.token_hash == token_hash)
            .returning(Authentication.user_id, Authentication.expires_at)
        )
        row = result.one_or_none()
        if row is None or row.expires_at <= datetime.now(UTC):
            return None
        return row.user_id

    async def delete_by_hash(self, token_hash: str) -> None:
        """Logout: remove the session; nothing happens if it is already gone."""
        await self.session.execute(
            delete(Authentication).where(Authentication.token_hash == token_hash)
        )
