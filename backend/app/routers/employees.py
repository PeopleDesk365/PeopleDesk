from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import require_roles, tenant_session
from app.models import UserRole
from app.schemas.employee import EmployeeCreate, EmployeeResponse
from app.security import AccessClaims
from app.services import employee as employee_service

router = APIRouter(prefix="/employees", tags=["employees"])

_manage_roles = require_roles(UserRole.OWNER, UserRole.HR_ADMIN)


@router.post("", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
async def create_employee(
    body: EmployeeCreate,
    claims: Annotated[AccessClaims, Depends(_manage_roles)],
    session: Annotated[AsyncSession, Depends(tenant_session)],
) -> EmployeeResponse:
    try:
        employee = await employee_service.create_employee(session, org_id=claims.org_id, data=body)
    except employee_service.InvalidEmployeeReference:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Invalid department, manager, or user"
        ) from None
    except employee_service.DuplicateEmployeeCode:
        raise HTTPException(status.HTTP_409_CONFLICT, "Employee code already exists") from None
    except employee_service.EmailAlreadyInUse:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "This email is already in use"
        ) from None
    except employee_service.UserAlreadyLinked:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "This user is already linked to an employee"
        ) from None
    return EmployeeResponse.model_validate(employee)