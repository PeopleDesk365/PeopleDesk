from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import require_roles, tenant_session
from app.models import UserRole
from app.schemas.department import DepartmentCreate, DepartmentResponse, DepartmentUpdate
from app.security import AccessClaims
from app.services import department as department_service

router = APIRouter(prefix="/departments", tags=["departments"])

_manage_roles = require_roles(UserRole.OWNER, UserRole.HR_ADMIN)


@router.get("", response_model=list[DepartmentResponse])
async def list_departments(
    session: Annotated[AsyncSession, Depends(tenant_session)],
    q: Annotated[str | None, Query(max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[DepartmentResponse]:
    departments = await department_service.list_departments(
        session, q=q, limit=limit, offset=offset
    )
    return [DepartmentResponse.model_validate(d) for d in departments]


@router.get("/{department_id}", response_model=DepartmentResponse)
async def get_department(
    department_id: UUID,
    session: Annotated[AsyncSession, Depends(tenant_session)],
) -> DepartmentResponse:
    try:
        department = await department_service.get_department(session, department_id)
    except department_service.DepartmentNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Department not found") from None
    return DepartmentResponse.model_validate(department)


@router.post("", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
async def create_department(
    body: DepartmentCreate,
    claims: Annotated[AccessClaims, Depends(_manage_roles)],
    session: Annotated[AsyncSession, Depends(tenant_session)],
) -> DepartmentResponse:
    try:
        department = await department_service.create_department(session, claims.org_id, body)
    except department_service.DepartmentNameTaken:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "A department with this name already exists"
        ) from None
    return DepartmentResponse.model_validate(department)


@router.patch("/{department_id}", response_model=DepartmentResponse)
async def update_department(
    department_id: UUID,
    body: DepartmentUpdate,
    _claims: Annotated[AccessClaims, Depends(_manage_roles)],
    session: Annotated[AsyncSession, Depends(tenant_session)],
) -> DepartmentResponse:
    try:
        department = await department_service.update_department(session, department_id, body)
    except department_service.DepartmentNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Department not found") from None
    except department_service.DepartmentNameTaken:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "A department with this name already exists"
        ) from None
    return DepartmentResponse.model_validate(department)


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_department(
    department_id: UUID,
    _claims: Annotated[AccessClaims, Depends(_manage_roles)],
    session: Annotated[AsyncSession, Depends(tenant_session)],
) -> None:
    try:
        await department_service.delete_department(session, department_id)
    except department_service.DepartmentNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Department not found") from None
    except department_service.DepartmentInUse:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Cannot delete a department that still has employees assigned",
        ) from None
