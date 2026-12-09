from typing import Annotated
from uuid import UUID

from pydantic import EmailStr, Field, SecretStr, StringConstraints, field_validator

from app.models import UserRole
from app.schemas.base import RequestBase, ResponseBase


class SignupRequest(RequestBase):
    org_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    email: EmailStr
    # SecretStr keeps the password out of logs, repr() and error output.
    password: Annotated[SecretStr, Field(min_length=8, max_length=128)]

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        # users.email has CHECK (email = lower(email)) and is unique across all orgs.
        return value.lower()


class SignupResponse(ResponseBase):
    """The created owner user (id = user id)."""

    org_id: UUID
    email: str
    role: UserRole
