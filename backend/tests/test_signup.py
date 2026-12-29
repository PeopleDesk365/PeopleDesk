from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Org, Role, User
from app.security import decode_access_token


@pytest.fixture
def valid() -> dict[str, str]:
    # Unique email per test: the dev database may already hold users created by hand.
    return {
        "org_name": "Acme Corp",
        "email": f"Owner-{uuid4().hex}@Example.com",
        "password": "correct-horse",
    }


async def test_signup_creates_org_and_owner(
    client: AsyncClient, valid: dict[str, str], session: AsyncSession
) -> None:
    res = await client.post("/auth/signup", json=valid)

    assert res.status_code == 201
    body = res.json()
    assert body["email"] == valid["email"].lower()
    assert body["role"] == "owner"
    assert "password" not in body and "password_hash" not in body

    user = await session.get(User, body["id"])
    org = await session.get(Org, body["org_id"])
    assert user is not None and org is not None
    assert org.name == "Acme Corp"
    assert user.password_hash != valid["password"]


async def test_signup_duplicate_email_is_409(client: AsyncClient, valid: dict[str, str]) -> None:
    assert (await client.post("/auth/signup", json=valid)).status_code == 201

    # Same email in a different case, for a different org.
    res = await client.post(
        "/auth/signup", json={**valid, "org_name": "Other Co", "email": valid["email"].upper()}
    )

    assert res.status_code == 409


async def test_duplicate_signup_leaves_no_orphan_org(
    client: AsyncClient, valid: dict[str, str], session: AsyncSession
) -> None:
    await client.post("/auth/signup", json=valid)
    await client.post("/auth/signup", json={**valid, "org_name": "Orphan Co"})

    orphans = await session.scalars(select(Org).where(Org.name == "Orphan Co"))
    assert orphans.all() == []


async def test_signup_rejects_invalid_input(client: AsyncClient, valid: dict[str, str]) -> None:
    cases = [
        {**valid, "password": "short"},
        {**valid, "email": "not-an-email"},
        {**valid, "org_name": "   "},
        {**valid, "role": "owner"},  # unknown field
    ]
    for payload in cases:
        res = await client.post("/auth/signup", json=payload)
        assert res.status_code == 422, payload


async def test_owner_role_survives_login_and_refresh(
    client: AsyncClient, valid: dict[str, str], session: AsyncSession
) -> None:
    signup = await client.post("/auth/signup", json=valid)
    assert signup.status_code == 201
    name = await session.scalar(
        select(Role.name).join(User, User.role_id == Role.id).where(User.id == signup.json()["id"])
    )
    assert name == "owner"

    login = await client.post(
        "/auth/login", json={"email": valid["email"], "password": valid["password"]}
    )
    assert login.status_code == 200
    refresh = await client.post(
        "/auth/refresh", json={"refresh_token": login.json()["refresh_token"]}
    )
    assert refresh.status_code == 200
    for response in (login, refresh):
        claims = decode_access_token(response.json()["access_token"])
        assert claims is not None and claims.role.value == "owner"
