
from typing import Annotated,Self
from uuid import UUID
from datetime import datetime
from pydantic import AfterValidator, EmailStr, Field, SecretStr,BaseModel,model_validator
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


class UpdateUserRequest(BaseModel):
    email: EmailStr | None = None
    role: UserRole | None = None

    @model_validator(mode="after")
    def validate_fields(self) -> Self:
        if self.email is None and self.role is None:
            raise ValueError("At least one field (email or role) must be provided")

        return self  


class UpdateUserStatusRequest(BaseModel):
    is_active: bool    