from typing import Any, ClassVar

from app.models import Org, OrgStatus
from app.repositories.base import BaseRepository


class OrgRepository(BaseRepository[Org]):
    model = Org
    search_fields = ("name",)
    soft_delete_values: ClassVar[dict[str, Any]] = {"status": OrgStatus.SUSPENDED}
