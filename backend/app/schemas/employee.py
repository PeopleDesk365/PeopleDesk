from datetime import date
from typing import Annotated
from uuid import UUID

from pydantic import EmailStr, StringConstraints

from app.models import EmployeeStatus, EmploymentType
from app.schemas.base import RequestBase, ResponseBase

EmployeeCode = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class EmployeeCreate(RequestBase):
    employee_code: EmployeeCode
    first_name: Name
    last_name: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=100)] = (
        None
    )
    work_email: EmailStr | None = None
    phone: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=30)] = None
    designation: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=100)] = (
        None
    )
    department_id: UUID | None = None
    manager_id: UUID | None = None
    employment_type: EmploymentType
    date_of_joining: date
    date_of_exit: date | None = None


class EmployeeUpdate(RequestBase):
    employee_code: EmployeeCode | None = None
    first_name: Name | None = None
    last_name: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=100)] = (
        None
    )
    work_email: EmailStr | None = None
    phone: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=30)] = None
    designation: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=100)] = (
        None
    )
    department_id: UUID | None = None
    manager_id: UUID | None = None
    employment_type: EmploymentType | None = None
    status: EmployeeStatus | None = None
    date_of_joining: date | None = None
    date_of_exit: date | None = None


class EmployeeResponse(ResponseBase):
    org_id: UUID
    user_id: UUID | None
    employee_code: str
    first_name: str
    last_name: str | None
    work_email: str | None
    phone: str | None
    designation: str | None
    department_id: UUID | None
    manager_id: UUID | None
    employment_type: EmploymentType
    status: EmployeeStatus
    date_of_joining: date
    date_of_exit: date | None
