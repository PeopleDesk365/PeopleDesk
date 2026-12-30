from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.deps import require_permission
from app.permissions import Permission
from app.schemas.role import RoleResponse
from app.security import AccessClaims
from app.services import roles

router = APIRouter(prefix="/roles", tags=["roles"])


@router.get("")
async def get_roles(
    claims: Annotated[AccessClaims, Depends(require_permission(Permission.LIST_ROLES))],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[RoleResponse]:
    """List roles the caller may assign when creating a user."""
    rows = await roles.list_assignable_roles(session, claims.role)
    return [RoleResponse.model_validate(row) for row in rows]
