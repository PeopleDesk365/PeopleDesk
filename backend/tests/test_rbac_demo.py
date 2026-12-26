"""Run only on an isolated demo database. All test changes roll back."""

from uuid import uuid4

from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import engine, get_session
from app.main import app
from app.models import Org, User, UserRole
from app.security import create_access_token, hash_password


async def test_role_lifecycle():
    async with engine.connect() as conn, conn.begin() as transaction:
        session = AsyncSession(
            bind=conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
        )
        app.dependency_overrides[get_session] = lambda: session
        try:
            org, other = Org(name="Demo"), Org(name="Outside")
            session.add_all([org, other])
            await session.flush()
            password = str(uuid4())
            hashed = await hash_password(password)

            def account(team, role):
                return User(
                    org_id=team.id, email=f"{uuid4()}@example.com", password_hash=hashed, role=role
                )

            owner = account(org, UserRole.OWNER)
            member = account(org, UserRole.EMPLOYEE)
            outsider = account(other, UserRole.EMPLOYEE)
            session.add_all([owner, member, outsider])
            await session.commit()

            def bearer(token):
                return {"Authorization": f"Bearer {token}"}

            admin = bearer(create_access_token(owner.id, org.id, owner.role))
            path = f"/rbac/users/{member.id}/role"
            promote = {"role": "hr_admin"}
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:

                async def read(headers):
                    return await client.get("/rbac/directory", headers=headers)

                assert (await read({})).status_code == 401
                login = (
                    await client.post(
                        "/auth/login", json={"email": member.email, "password": password}
                    )
                ).json()
                employee = bearer(login["access_token"])
                assert (await read(employee)).status_code == 403
                for target in (owner, outsider):
                    assert (
                        await client.patch(
                            f"/rbac/users/{target.id}/role", headers=admin, json=promote
                        )
                    ).status_code == 404
                assert (
                    await client.patch(path, headers=admin, json={"role": "owner"})
                ).status_code == 422
                assert (await client.patch(path, headers=admin, json=promote)).status_code == 200
                assert (await read(employee)).status_code == 401

                async def refresh(tokens):
                    return (
                        await client.post(
                            "/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
                        )
                    ).json()

                first = await refresh(login)
                hr = bearer(first["access_token"])
                queries = []
                event.listen(
                    conn.sync_connection,
                    "before_cursor_execute",
                    lambda c, cur, sql, *args: queries.append(sql),
                )
                result = await read(hr)
                assert {u["email"] for u in result.json()} == {owner.email, member.email}
                assert len([q for q in queries if q.strip().upper().startswith("SELECT")]) == 2
                assert (await client.patch(path, headers=hr, json=promote)).status_code == 403
                assert (
                    await client.patch(path, headers=admin, json={"role": "employee"})
                ).status_code == 200
                assert (await read(hr)).status_code == 401
                assert (
                    await read(bearer((await refresh(first))["access_token"]))
                ).status_code == 403
        finally:
            app.dependency_overrides.pop(get_session, None)
            await session.close()
            await transaction.rollback()
