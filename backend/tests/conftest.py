from collections.abc import AsyncIterator
from typing import Annotated

import pytest
from fastapi import Depends
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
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
    async def _tenant_session(
        claims: Annotated[AccessClaims, Depends(current_user)],
    ) -> AsyncIterator[AsyncSession]:
        await session.execute(
            text("SELECT set_config('app.org_id', :org_id, true)"),
            {"org_id": str(claims.org_id)},
        )
        yield session

    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[tenant_session] = _tenant_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()
