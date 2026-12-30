from collections.abc import AsyncIterator, Callable, Coroutine
from typing import Annotated, Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionLocal
from app.permissions import Permission, permissions_for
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


def require_permission(
    permission: Permission,
) -> Callable[..., Coroutine[Any, Any, AccessClaims]]:
    """Check the verified JWT role without loading the user again."""

    async def check(
        claims: Annotated[AccessClaims, Depends(current_user)],
    ) -> AccessClaims:
        if permission not in permissions_for(claims.role):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Permission denied")
        return claims

    return check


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
