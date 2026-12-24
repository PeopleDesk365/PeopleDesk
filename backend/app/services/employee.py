from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Department, Employee, EmployeeStatus
from app.repositories.employee import EmployeeRepository
from app.schemas.employee import EmployeeCreate, EmployeeUpdate


class EmployeeNotFound(Exception):
    """No employee with this id in the current org (RLS hides other orgs)."""


class DuplicateEmployeeCode(Exception):
    """employee_code is already used in this org."""


class InvalidEmployeeReference(Exception):
    """department_id or manager_id does not exist in this org."""


async def list_employees(
    session: AsyncSession, *, q: str | None, limit: int, offset: int
) -> list[Employee]:
    return await EmployeeRepository(session).get_all(q=q, limit=limit, offset=offset)


async def get_employee(session: AsyncSession, employee_id: UUID) -> Employee:
    employee = await EmployeeRepository(session).get(employee_id)
    if employee is None:
        raise EmployeeNotFound
    return employee


async def create_employee(session: AsyncSession, *, org_id: UUID, data: EmployeeCreate) -> Employee:
    await _validate_references(
        session, department_id=data.department_id, manager_id=data.manager_id
    )
    repo = EmployeeRepository(session)
    try:
        employee = await repo.create(org_id=org_id, user_id=None, **data.model_dump())
        await session.commit()
        await session.refresh(employee)
    except IntegrityError as exc:
        await session.rollback()
        if _is_duplicate_employee_code(exc):
            raise DuplicateEmployeeCode from exc
        raise
    return employee


async def update_employee(
    session: AsyncSession, employee_id: UUID, data: EmployeeUpdate
) -> Employee:
    values = data.model_dump(exclude_unset=True)
    department_id = values.get("department_id")
    manager_id = values.get("manager_id")
    if department_id is not None or manager_id is not None:
        await _validate_references(
            session,
            department_id=department_id,
            manager_id=manager_id,
            exclude_employee_id=employee_id if manager_id is not None else None,
        )
    repo = EmployeeRepository(session)
    try:
        employee = await repo.update(employee_id, **values)
        if employee is None:
            raise EmployeeNotFound
        await session.commit()
        await session.refresh(employee)
    except IntegrityError as exc:
        await session.rollback()
        if _is_duplicate_employee_code(exc):
            raise DuplicateEmployeeCode from exc
        raise
    return employee


async def exit_employee(session: AsyncSession, employee_id: UUID) -> Employee:
    repo = EmployeeRepository(session)
    employee = await repo.get(employee_id)
    if employee is None:
        raise EmployeeNotFound
    exit_values: dict[str, object] = {"status": EmployeeStatus.EXITED}
    if employee.date_of_exit is None:
        exit_values["date_of_exit"] = datetime.now(UTC).date()
    employee = await repo.update(employee_id, **exit_values)
    assert employee is not None
    await session.commit()
    await session.refresh(employee)
    return employee


async def _validate_references(
    session: AsyncSession,
    *,
    department_id: UUID | None,
    manager_id: UUID | None,
    exclude_employee_id: UUID | None = None,
) -> None:
    if department_id is not None and await session.get(Department, department_id) is None:
        raise InvalidEmployeeReference
    if manager_id is not None:
        if manager_id == exclude_employee_id:
            raise InvalidEmployeeReference
        if await EmployeeRepository(session).get(manager_id) is None:
            raise InvalidEmployeeReference


def _is_duplicate_employee_code(exc: IntegrityError) -> bool:
    orig = str(exc.orig)
    return "uq_employees_org_id_lower_employee_code" in orig or "employee_code" in orig.lower()
