from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, EmailStr, Field, SecretStr, StringConstraints

from app.models import UserRole
from app.permissions import Permission
from app.schemas.base import RequestBase, ResponseBase

# users.email has CHECK (email = lower(email)) and is unique across all orgs.
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class SignupRequest(RequestBase):
    org_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    email: Email
    # SecretStr keeps the password out of logs, repr() and error output.
    password: Annotated[SecretStr, Field(min_length=8, max_length=128)]


class SignupResponse(ResponseBase):
    """The created owner user (id = user id)."""

    org_id: UUID
    email: str
    role: UserRole


class LoginRequest(RequestBase):
    email: Email
    # max_length: a huge "password" would make argon2 burn CPU.
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)]


class TokenResponse(BaseModel):
    """Login and refresh: the access token's expiry is inside the JWT itself."""

    access_token: str
    refresh_token: str


class RefreshTokenRequest(RequestBase):
    """Refresh and logout. Real tokens are 43 characters."""

    refresh_token: Annotated[SecretStr, Field(min_length=1, max_length=100)]


class MeResponse(ResponseBase):
    """The signed-in user (id = user id)."""

    org_id: UUID
    email: str
    role: UserRole
    permissions: list[Permission]
