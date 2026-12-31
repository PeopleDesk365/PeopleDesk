from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy import func, select

from app.models import Employee, EmployeeStatus
from app.repositories.base import BaseRepository


class EmployeeRepository(BaseRepository[Employee]):
    model = Employee
    search_fields = ("employee_code", "first_name", "last_name", "work_email")
    soft_delete_values: ClassVar[dict[str, Any]] = {"status": EmployeeStatus.EXITED}

    async def get_by_work_email(self, work_email: str) -> Employee | None:
        normalized = work_email.lower()
        return await self.session.scalar(
            select(Employee).where(func.lower(Employee.work_email) == normalized)
        )

    async def get_by_user_id(self, user_id: UUID) -> Employee | None:
        return await self.session.scalar(select(Employee).where(Employee.user_id == user_id))