from typing import Any, ClassVar

from app.models import Employee, EmployeeStatus
from app.repositories.base import BaseRepository


class EmployeeRepository(BaseRepository[Employee]):
    model = Employee
    search_fields = ("employee_code", "first_name", "last_name", "work_email")
    soft_delete_values: ClassVar[dict[str, Any]] = {"status": EmployeeStatus.EXITED}
