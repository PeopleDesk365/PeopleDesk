from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from httpx import AsyncClient

from app.config import settings
from app.deps import require_permission
from app.models import UserRole
from app.permissions import Permission, can_assign_role
from app.security import AccessClaims, create_access_token


@pytest.mark.parametrize(
    ("actor", "allowed"),
    [
        (UserRole.OWNER, {UserRole.EMPLOYEE, UserRole.HR_ADMIN}),
        (UserRole.HR_ADMIN, {UserRole.EMPLOYEE}),
        (UserRole.EMPLOYEE, set()),
    ],
)
def test_creation_targets(actor: UserRole, allowed: set[UserRole]) -> None:
    assert {role for role in UserRole if can_assign_role(actor, role)} == allowed


async def test_granting_hr_requires_owner() -> None:
    check = require_permission(Permission.ASSIGN_HR_ADMIN)
    owner = AccessClaims(uuid4(), uuid4(), UserRole.OWNER)
    assert await check(owner) == owner
    for role in (UserRole.HR_ADMIN, UserRole.EMPLOYEE):
        with pytest.raises(HTTPException) as exc:
            await check(AccessClaims(uuid4(), uuid4(), role))
        assert exc.value.status_code == 403


async def test_expired_token(client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "access_token_minutes", -1)
    token = create_access_token(uuid4(), uuid4(), UserRole.OWNER)
    result = await client.get("/roles", headers={"Authorization": f"Bearer {token}"})
    assert result.status_code == 401


async def test_me_permissions_and_stale_claims(client: AsyncClient) -> None:
    credentials = {"email": f"{uuid4().hex}@example.com", "password": "test-password"}
    signup = await client.post("/auth/signup", json={"org_name": "Example", **credentials})
    assert signup.status_code == 201
    login = await client.post("/auth/login", json=credentials)
    assert login.status_code == 200
    token = login.json()["access_token"]
    me = await client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["permissions"] == ["roles.list", "users.assign_hr_admin", "users.create"]

    stale = create_access_token(UUID(me.json()["id"]), UUID(me.json()["org_id"]), UserRole.EMPLOYEE)
    response = await client.get("/auth/me", headers={"Authorization": f"Bearer {stale}"})
    assert response.status_code == 401
