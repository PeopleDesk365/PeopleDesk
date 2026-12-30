from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models import UserRole


class RoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: UserRole
