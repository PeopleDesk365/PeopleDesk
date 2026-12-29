from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Role(Base):
    """Built-in roles shared by all organisations."""

    __tablename__ = "roles"

    name: Mapped[str] = mapped_column(unique=True)
