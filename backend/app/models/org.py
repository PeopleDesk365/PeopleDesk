from enum import StrEnum

from sqlalchemy import Enum
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class OrgStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"


class Org(Base):
    __tablename__ = "orgs"

    name: Mapped[str]
    status: Mapped[OrgStatus] = mapped_column(
        Enum(
            OrgStatus,
            name="org_status",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda e: [m.value for m in e],
        ),
        server_default=OrgStatus.ACTIVE.value,
    )
