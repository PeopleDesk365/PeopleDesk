from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Role, UserRole
from app.security import create_access_token


def headers(role: UserRole) -> dict[str, str]:
    token = create_access_token(uuid4(), uuid4(), role)
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize(
    ("actor", "expected"),
    [
        (UserRole.OWNER, ["employee", "hr_admin"]),
        (UserRole.HR_ADMIN, ["employee"]),
    ],
)
async def test_assignable_roles(
    client: AsyncClient, session: AsyncSession, actor: UserRole, expected: list[str]
) -> None:
    result = await client.get("/roles", headers=headers(actor))
    assert result.status_code == 200
    ids = {row.name: str(row.id) for row in await session.scalars(select(Role))}
    assert result.json() == [{"id": ids[name], "name": name} for name in expected]


async def test_employee_cannot_list_roles(client: AsyncClient) -> None:
    result = await client.get("/roles", headers=headers(UserRole.EMPLOYEE))
    assert result.status_code == 403


async def test_roles_requires_login(client: AsyncClient) -> None:
    assert (await client.get("/roles")).status_code == 401


async def test_roles_rejects_invalid_token(client: AsyncClient) -> None:
    result = await client.get("/roles", headers={"Authorization": "Bearer invalid"})
    assert result.status_code == 401
