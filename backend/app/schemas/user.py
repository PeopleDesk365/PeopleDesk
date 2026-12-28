
from typing import Annotated
from uuid import UUID
from datetime import datetime

from pydantic import AfterValidator, EmailStr, Field, SecretStr,BaseModel

from app.models import UserRole
from app.schemas.base import RequestBase, ResponseBase


# Normalize email to lowercase before database insertion.
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class CreateUserRequest(RequestBase):
    email: Email

    password: Annotated[
        SecretStr,
        Field(min_length=8, max_length=128)
    ]

    role: UserRole


class UserResponse(ResponseBase):
    org_id: UUID
    email: str
    role: UserRole
    is_active: bool
    last_login_at: datetime | None

class UserListResponse(BaseModel):
    items: list[UserResponse]
    total: int
    limit: int
    offset: int