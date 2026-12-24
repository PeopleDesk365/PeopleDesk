from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import require_hr_admin, tenant_session
from app.schemas.employee import EmployeeCreate, EmployeeResponse, EmployeeUpdate
from app.security import AccessClaims
from app.services import employee as employee_service

router = APIRouter(prefix="/employees", tags=["employees"])


@router.get("")
async def list_employees(
    _: Annotated[AccessClaims, Depends(require_hr_admin)],
    session: Annotated[AsyncSession, Depends(tenant_session)],
    q: Annotated[str | None, Query(max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[EmployeeResponse]:
    employees = await employee_service.list_employees(session, q=q, limit=limit, offset=offset)
    return [EmployeeResponse.model_validate(e) for e in employees]


@router.get("/{employee_id}")
async def get_employee(
    employee_id: UUID,
    _: Annotated[AccessClaims, Depends(require_hr_admin)],
    session: Annotated[AsyncSession, Depends(tenant_session)],
) -> EmployeeResponse:
    try:
        employee = await employee_service.get_employee(session, employee_id)
    except employee_service.EmployeeNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found") from None
    return EmployeeResponse.model_validate(employee)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_employee(
    body: EmployeeCreate,
    claims: Annotated[AccessClaims, Depends(require_hr_admin)],
    session: Annotated[AsyncSession, Depends(tenant_session)],
) -> EmployeeResponse:
    try:
        employee = await employee_service.create_employee(session, org_id=claims.org_id, data=body)
    except employee_service.DuplicateEmployeeCode:
        raise HTTPException(status.HTTP_409_CONFLICT, "Employee code already exists") from None
    except employee_service.InvalidEmployeeReference:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invalid department or manager") from None
    return EmployeeResponse.model_validate(employee)


@router.patch("/{employee_id}")
async def update_employee(
    employee_id: UUID,
    body: EmployeeUpdate,
    _: Annotated[AccessClaims, Depends(require_hr_admin)],
    session: Annotated[AsyncSession, Depends(tenant_session)],
) -> EmployeeResponse:
    try:
        employee = await employee_service.update_employee(session, employee_id, body)
    except employee_service.EmployeeNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found") from None
    except employee_service.DuplicateEmployeeCode:
        raise HTTPException(status.HTTP_409_CONFLICT, "Employee code already exists") from None
    except employee_service.InvalidEmployeeReference:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invalid department or manager") from None
    return EmployeeResponse.model_validate(employee)


@router.delete("/{employee_id}")
async def exit_employee(
    employee_id: UUID,
    _: Annotated[AccessClaims, Depends(require_hr_admin)],
    session: Annotated[AsyncSession, Depends(tenant_session)],
) -> EmployeeResponse:
    try:
        employee = await employee_service.exit_employee(session, employee_id)
    except employee_service.EmployeeNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found") from None
    return EmployeeResponse.model_validate(employee)
