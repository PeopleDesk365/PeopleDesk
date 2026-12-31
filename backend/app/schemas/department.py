from typing import Annotated
from uuid import UUID

from pydantic import StringConstraints

from app.schemas.base import RequestBase, ResponseBase

DepartmentName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class DepartmentCreate(RequestBase):
    name: DepartmentName


class DepartmentUpdate(RequestBase):
    name: DepartmentName


class DepartmentResponse(ResponseBase):
    org_id: UUID
    name: str
