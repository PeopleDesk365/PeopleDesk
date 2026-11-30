from sqlalchemy.ext.asyncio import create_async_engine

from app.config import settings

# Runtime engine connects as peopledesk_app, so every query is subject to RLS.
engine = create_async_engine(settings.app_database_url, pool_pre_ping=True)
