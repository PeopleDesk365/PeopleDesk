from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Department, Employee, EmployeeStatus, EmploymentType, User
from app.repositories.employee import EmployeeRepository
from app.repositories.user import UserRepository
from app.schemas.employee import EmployeeCreate


class InvalidEmployeeReference(Exception):
    """department_id, manager_id, or user_id does not exist in this org."""


class DuplicateEmployeeCode(Exception):
    """employee_code is already used in this org."""


class EmailAlreadyInUse(Exception):
    """work_email matches another employee's work_email or a user's login email."""


class UserAlreadyLinked(Exception):
    """This user is already linked to another employee."""


async def create_employee(session: AsyncSession, *, org_id: UUID, data: EmployeeCreate) -> Employee:
    department_id = data.department_id
    manager_id = data.manager_id
    user_id = data.user_id
    work_email = data.work_email.lower()

    await _validate_references(
        session,
        org_id=org_id,
        department_id=department_id,
        manager_id=manager_id,
        user_id=user_id,
    )
    await _ensure_email_available(session, work_email)

    employment_type = data.employment_type or EmploymentType.FULL_TIME
    date_of_joining = data.date_of_joining or datetime.now(UTC).date()

    repo = EmployeeRepository(session)
    try:
        employee = await repo.create(
            org_id=org_id,
            user_id=user_id,
            employee_code=data.employee_code,
            first_name=data.first_name,
            last_name=data.last_name,
            work_email=work_email,
            phone=data.phone,
            designation=data.designation,
            department_id=department_id,
            manager_id=manager_id,
            employment_type=employment_type,
            status=EmployeeStatus.ACTIVE,
            date_of_joining=date_of_joining,
            date_of_exit=None,
        )
        await session.commit()
        await session.refresh(employee)
    except IntegrityError as exc:
        await session.rollback()
        if _is_duplicate_employee_code(exc):
            raise DuplicateEmployeeCode from exc
        if _is_duplicate_work_email(exc):
            raise EmailAlreadyInUse from exc
        if _is_user_already_linked(exc):
            raise UserAlreadyLinked from exc
        if _is_invalid_reference_fk(exc):
            raise InvalidEmployeeReference from exc
        raise
    return employee


async def _validate_references(
    session: AsyncSession,
    *,
    org_id: UUID,
    department_id: UUID | None,
    manager_id: UUID | None,
    user_id: UUID | None,
) -> None:
    if department_id is not None and await session.get(Department, department_id) is None:
        raise InvalidEmployeeReference
    if manager_id is not None:
        manager = await EmployeeRepository(session).get(manager_id)
        if manager is None or manager.status != EmployeeStatus.ACTIVE:
            raise InvalidEmployeeReference
    if user_id is not None:
        user = await session.get(User, user_id)
        if user is None or user.org_id != org_id:
            raise InvalidEmployeeReference
        if await EmployeeRepository(session).get_by_user_id(user_id) is not None:
            raise UserAlreadyLinked


async def _ensure_email_available(session: AsyncSession, work_email: str) -> None:
    if await UserRepository(session).get_by_email(work_email) is not None:
        raise EmailAlreadyInUse
    if await EmployeeRepository(session).get_by_work_email(work_email) is not None:
        raise EmailAlreadyInUse


def _is_duplicate_employee_code(exc: IntegrityError) -> bool:
    orig = str(exc.orig)
    return "uq_employees_org_id_lower_employee_code" in orig or (
        "employee_code" in orig.lower() and "unique" in orig.lower()
    )


def _is_duplicate_work_email(exc: IntegrityError) -> bool:
    return "uq_employees_lower_work_email" in str(exc.orig)


def _is_user_already_linked(exc: IntegrityError) -> bool:
    orig = str(exc.orig)
    return "uq_employees_user_id" in orig or (
        "user_id" in orig.lower() and "unique" in orig.lower()
    )


def _is_invalid_reference_fk(exc: IntegrityError) -> bool:
    orig = str(exc.orig)
    return "fk_employees" in orig