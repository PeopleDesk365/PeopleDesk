from collections.abc import AsyncIterator
from typing import Annotated, Any

import pytest
from fastapi import Depends
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import engine, get_session
from app.deps import current_user, tenant_session
from app.main import app
from app.security import AccessClaims

# Tests run against a real Postgres (the compose `db`, migrations applied), as peopledesk_app.


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """A session inside an outer transaction that is rolled back after the test.

    The app's commit()/rollback() only touch a savepoint, so no test data is left behind.
    """
    async with engine.connect() as conn:
        outer = await conn.begin()
        session = AsyncSession(
            bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        yield session
        await session.close()
        await outer.rollback()


@pytest.fixture
async def client(session: AsyncSession) -> AsyncIterator[AsyncClient]:
    org_holder: dict[str, str] = {"org_id": ""}

    @event.listens_for(session.sync_session, "after_begin")
    def _set_org_on_begin(_session: Any, _transaction: Any, connection: Any) -> None:
        org_id = org_holder["org_id"]
        if org_id:
            connection.execute(
                text("SELECT set_config('app.org_id', :org_id, true)"),
                {"org_id": org_id},
            )

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        yield session

    async def override_tenant(
        claims: Annotated[AccessClaims, Depends(current_user)],
    ) -> AsyncIterator[AsyncSession]:
        org_holder["org_id"] = str(claims.org_id)
        await session.execute(
            text("SELECT set_config('app.org_id', :org_id, true)"),
            {"org_id": org_holder["org_id"]},
        )
        yield session

    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[tenant_session] = override_tenant
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


def auth_header(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}
