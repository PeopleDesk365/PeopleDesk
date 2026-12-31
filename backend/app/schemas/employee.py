import re
from datetime import date
from typing import Annotated
from uuid import UUID

from pydantic import Field, field_validator

from app.models import EmployeeStatus, EmploymentType
from app.schemas.auth import Email
from app.schemas.base import RequestBase, ResponseBase

# No whitespace; length enforced by pattern.
EmployeeCode = Annotated[str, Field(pattern=r"^\S{4,8}$")]
PersonName = Annotated[str, Field(pattern=r"^\S{3,25}$")]
Phone = Annotated[str, Field(pattern=r"^\S{1,30}$", min_length=1, max_length=30)]
DesignationStr = Annotated[str, Field(min_length=3, max_length=50)]

class EmployeeCreate(RequestBase):
    """Create body: required HR fields plus optional fields defaulting to None.

    The client may omit optional keys or send explicit null; both mean "not set".
    Server defaults apply for employment_type and date_of_joining when null/omitted.
    """

    employee_code: EmployeeCode
    first_name: PersonName
    last_name: PersonName
    work_email: Email
    phone: Phone
    designation: DesignationStr
    employment_type: EmploymentType
    date_of_joining: date | None = None
    department_id: UUID | None = None
    manager_id: UUID | None = None
    user_id: UUID | None = None

    @field_validator("designation", mode="after")
    @classmethod
    def designation_spacing(cls, value: str) -> str:
        if value != value.strip():
            raise ValueError("Must not have leading or trailing spaces")
        if re.search(r"\s{2,}", value):
            raise ValueError("Must use only a single space between words")
        return value


class EmployeeResponse(ResponseBase):
    org_id: UUID
    user_id: UUID | None
    employee_code: str
    first_name: str
    last_name: str
    work_email: str
    phone: str
    designation: str
    department_id: UUID | None
    manager_id: UUID | None
    employment_type: EmploymentType
    status: EmployeeStatus
    date_of_joining: date
    date_of_exit: date | None