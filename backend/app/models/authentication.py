from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Authentication(Base):
    """One refresh token a user holds: one row per logged-in session.

    Outside RLS, like users: a refresh is looked up by its token before the org is known.
    """

    __tablename__ = "authentication"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # SHA-256 of the refresh token; the token itself is never stored.
    token_hash: Mapped[str] = mapped_column(unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
