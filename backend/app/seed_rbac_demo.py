"""Create a new isolated demo organization on a local development database."""

import asyncio
import secrets
from uuid import uuid4

from app.db import SessionLocal, engine
from app.models import Org, User, UserRole
from app.security import hash_password


async def seed():
    suffix = uuid4().hex[:10]
    accounts = []
    for role in (UserRole.OWNER, UserRole.EMPLOYEE):
        password = secrets.token_urlsafe(16)
        accounts.append(
            (role, f"{role.value}-{suffix}@example.com", password, await hash_password(password))
        )
    async with SessionLocal() as session:
        org = Org(name=f"RBAC demo {suffix}")
        session.add(org)
        await session.flush()
        for role, email, _, hashed in accounts:
            session.add(User(org_id=org.id, email=email, password_hash=hashed, role=role))
        await session.commit()
    await engine.dispose()
    for role, email, password, _ in accounts:
        print(role.value, email, password)


if __name__ == "__main__":
    if (
        input("Create two accounts in a NEW organization on your local development DB? Type demo: ")
        == "demo"
    ):
        asyncio.run(seed())
