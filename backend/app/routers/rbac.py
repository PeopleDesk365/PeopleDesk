"""Experimental access controls. All directory access is scoped explicitly."""

import logging
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.deps import current_user
from app.models import User, UserRole
from app.schemas.auth import MeResponse
from app.schemas.base import RequestBase
from app.security import AccessClaims

router = APIRouter(prefix="/rbac", tags=["RBAC prototype"])
Session = Annotated[AsyncSession, Depends(get_session)]
permissions = {
    UserRole.OWNER: ("directory:read", "roles:write"),
    UserRole.HR_ADMIN: ("directory:read",),
    UserRole.EMPLOYEE: (),
}


class Change(RequestBase):
    role: Literal["employee", "hr_admin"]


class Access(MeResponse):
    permissions: tuple[str, ...]


async def checked(
    session: Session, claims: Annotated[AccessClaims, Depends(current_user)]
) -> AccessClaims:
    # One statement sets transaction-local RLS context and checks the current grant.
    # Use get_session here, never layer this over tenant_session's after_begin hook.
    row = (
        await session.execute(
            text("""
        SELECT set_config('app.org_id', CAST(u.org_id AS text), true), u.role
        FROM users u JOIN orgs o ON o.id = u.org_id
        WHERE u.id = :uid AND u.org_id = :org AND u.is_active AND o.status = 'active'
        FOR SHARE OF u, o
    """),
            {"uid": claims.user_id, "org": claims.org_id},
        )
    ).first()
    if row is None or row.role != claims.role.value:
        raise HTTPException(401, "Refresh required", headers={"WWW-Authenticate": "Bearer"})
    return claims


Actor = Annotated[AccessClaims, Depends(checked)]


def require(actor: AccessClaims, permission: str) -> None:
    if permission not in permissions.get(actor.role, ()):
        raise HTTPException(403, "Insufficient permissions")


@router.get("/access")
async def access(session: Session, actor: Actor) -> Access:
    user = await session.get(User, actor.user_id)
    return Access(
        **MeResponse.model_validate(user).model_dump(), permissions=permissions[actor.role]
    )


@router.get("/directory")
async def directory(session: Session, actor: Actor) -> list[MeResponse]:
    require(actor, "directory:read")
    users = await session.scalars(
        select(User).where(User.org_id == actor.org_id, User.is_active).order_by(User.email)
    )
    return [MeResponse.model_validate(user) for user in users]


@router.patch("/users/{user_id}/role")
async def change_role(user_id: UUID, data: Change, session: Session, actor: Actor) -> MeResponse:
    require(actor, "roles:write")
    user = await session.scalar(
        select(User)
        .where(
            User.org_id == actor.org_id,
            User.id == user_id,
            User.is_active,
            User.role != UserRole.OWNER,
        )
        .with_for_update()
    )
    if user is None:
        raise HTTPException(404, "Eligible user not found")
    previous = user.role
    user.role = UserRole(data.role)
    await session.flush()
    await session.refresh(user)
    await session.commit()
    logging.getLogger(__name__).info(
        "role_change org=%s actor=%s target=%s from=%s to=%s",
        actor.org_id,
        actor.user_id,
        user.id,
        previous.value,
        user.role.value,
    )
    return MeResponse.model_validate(user)
