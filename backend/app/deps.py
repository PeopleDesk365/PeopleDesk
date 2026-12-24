from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionLocal
from app.models import UserRole
from app.security import AccessClaims, decode_access_token

# auto_error=False: a missing header gets our 401, not FastAPI's 403.
_bearer = HTTPBearer(auto_error=False)


async def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> AccessClaims:
    """The signed-in user, from the access token alone (no database lookup)."""
    claims = decode_access_token(credentials.credentials) if credentials else None
    if claims is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return claims


async def require_hr_admin(
    claims: Annotated[AccessClaims, Depends(current_user)],
) -> AccessClaims:
    if claims.role not in (UserRole.OWNER, UserRole.HR_ADMIN):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
    return claims


async def tenant_session(
    claims: Annotated[AccessClaims, Depends(current_user)],
) -> AsyncIterator[AsyncSession]:
    """A session whose every transaction is scoped to the user's org by RLS."""
    async with SessionLocal() as session:

        @event.listens_for(session.sync_session, "after_begin")
        def _set_org(_session: Any, _transaction: Any, connection: Any) -> None:
            # Transaction-local (true): never leaks to the next request on a pooled connection.
            connection.execute(
                text("SELECT set_config('app.org_id', :org_id, true)"),
                {"org_id": str(claims.org_id)},
            )

        yield session
