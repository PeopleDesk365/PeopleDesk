from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class RequestBase(BaseModel):
    # Unknown fields are rejected (422), so a client can't slip in e.g. "role" or "org_id".
    model_config = ConfigDict(extra="forbid")


class ResponseBase(BaseModel):
    # from_attributes: build straight from an ORM object with Model.model_validate(obj).
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
    updated_at: datetime
