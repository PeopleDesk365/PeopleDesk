from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Department
from app.repositories.department import DepartmentRepository
from app.schemas.department import DepartmentCreate, DepartmentUpdate


class DepartmentNotFound(Exception):
    """The department does not exist (or belongs to another org)."""


class DepartmentNameTaken(Exception):
    """Another department in this org already has the same name (case-insensitive)."""


class DepartmentInUse(Exception):
    """The department cannot be deleted because employees are still assigned to it."""


async def list_departments(
    session: AsyncSession, *, q: str | None = None, limit: int = 50, offset: int = 0
) -> list[Department]:
    return await DepartmentRepository(session).get_all(q=q, limit=limit, offset=offset)


async def get_department(session: AsyncSession, department_id: UUID) -> Department:
    department = await DepartmentRepository(session).get(department_id)
    if department is None:
        raise DepartmentNotFound
    return department


async def create_department(
    session: AsyncSession, org_id: UUID, data: DepartmentCreate
) -> Department:
    try:
        department = await DepartmentRepository(session).create(org_id=org_id, name=data.name)
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        if "uq_departments_org_id_lower_name" in str(exc.orig):
            raise DepartmentNameTaken from exc
        raise
    return department


async def update_department(
    session: AsyncSession, department_id: UUID, data: DepartmentUpdate
) -> Department:
    try:
        department = await DepartmentRepository(session).update(department_id, name=data.name)
        if department is None:
            raise DepartmentNotFound
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        if "uq_departments_org_id_lower_name" in str(exc.orig):
            raise DepartmentNameTaken from exc
        raise
    return department


async def delete_department(session: AsyncSession, department_id: UUID) -> None:
    try:
        department = await DepartmentRepository(session).delete(department_id)
        if department is None:
            raise DepartmentNotFound
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        if "fk_employees_org_id_department_id_departments" in str(exc.orig):
            raise DepartmentInUse from exc
        raise
