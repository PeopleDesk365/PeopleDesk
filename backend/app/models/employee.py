from datetime import date
from enum import StrEnum
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class EmploymentType(StrEnum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERN = "intern"


class EmployeeStatus(StrEnum):
    ACTIVE = "active"
    ON_NOTICE = "on_notice"
    EXITED = "exited"


class Employee(Base):
    __tablename__ = "employees"
    __table_args__ = (
        UniqueConstraint("org_id", "id"),
        Index(
            "uq_employees_org_id_lower_employee_code",
            "org_id",
            text("lower(employee_code)"),
            unique=True,
        ),
        ForeignKeyConstraint(["org_id", "user_id"], ["users.org_id", "users.id"]),
        ForeignKeyConstraint(["org_id", "department_id"], ["departments.org_id", "departments.id"]),
        ForeignKeyConstraint(["org_id", "manager_id"], ["employees.org_id", "employees.id"]),
        Index("ix_employees_org_id_department_id", "org_id", "department_id"),
        Index("ix_employees_org_id_manager_id", "org_id", "manager_id"),
        CheckConstraint("manager_id <> id", name="not_own_manager"),
        CheckConstraint("date_of_exit >= date_of_joining", name="exit_after_joining"),
    )

    org_id: Mapped[UUID] = mapped_column(ForeignKey("orgs.id"))
    user_id: Mapped[UUID | None] = mapped_column(unique=True)
    employee_code: Mapped[str]
    first_name: Mapped[str]
    last_name: Mapped[str | None]
    work_email: Mapped[str | None]
    phone: Mapped[str | None]
    designation: Mapped[str | None]
    department_id: Mapped[UUID | None]
    manager_id: Mapped[UUID | None]
    employment_type: Mapped[EmploymentType] = mapped_column(
        Enum(
            EmploymentType,
            name="employment_type",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda e: [m.value for m in e],
        )
    )
    status: Mapped[EmployeeStatus] = mapped_column(
        Enum(
            EmployeeStatus,
            name="employee_status",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda e: [m.value for m in e],
        ),
        server_default=EmployeeStatus.ACTIVE.value,
    )
    date_of_joining: Mapped[date]
    date_of_exit: Mapped[date | None]
