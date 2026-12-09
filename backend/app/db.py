from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings

# Runtime engine connects as peopledesk_app, so every query is subject to RLS.
engine = create_async_engine(settings.app_database_url, pool_pre_ping=True)

# expire_on_commit=False: objects stay readable after commit (async code can't lazy-reload).
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """One session per request. Anything not committed is rolled back when it closes."""
    async with SessionLocal() as session:
        yield session
