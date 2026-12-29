
from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status,Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.deps import current_user
from app.schemas.user import CreateUserRequest, UserResponse
from app.security import AccessClaims
import app.services.user as user_service
from app.models import UserRole
from app.schemas.user import (
    CreateUserRequest,
    UserListResponse,
    UserResponse,
)
from app.schemas.user import UpdateUserRequest

router = APIRouter(
    prefix="/users",
    tags=["users"],
)


Session = Annotated[
    AsyncSession,
    Depends(get_session),
]


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    body: CreateUserRequest,
    session: Session,
    claims: Annotated[
        AccessClaims,
        Depends(current_user),
    ],
) -> UserResponse:

    try:
        user = await user_service.create_user(
            session=session,
            claims=claims,
            data=body,
        )

    except user_service.EmailAlreadyExists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from None

    except user_service.UserCreationForbidden:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to create this user",
        ) from None

    return UserResponse.model_validate(user)


@router.get(
    "",
    response_model=UserListResponse,
    status_code=status.HTTP_200_OK,
)
async def get_users(
    session: Session,
    claims: Annotated[
        AccessClaims,
        Depends(current_user),
    ],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    q: str | None = Query(default=None, max_length=255),
    role: UserRole | None = Query(default=None),
    is_active: bool | None = Query(default=None),
) -> UserListResponse:

    try:
        users, total = await user_service.get_users(
            session=session,
            claims=claims,
            limit=limit,
            offset=offset,
            q=q,
            role=role,
            is_active=is_active,
        )

    except user_service.UserListingForbidden:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to view users",
        ) from None

    return UserListResponse(
        items=[
            UserResponse.model_validate(user)
            for user in users
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
)
async def get_user_by_id(
    user_id: UUID,
    session: Session,
    claims: Annotated[
        AccessClaims,
        Depends(current_user),
    ],
) -> UserResponse:

    try:
        user = await user_service.get_user_by_id(
            session=session,
            claims=claims,
            user_id=user_id,
        )

    except user_service.UserViewingForbidden:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to view user details",
        ) from None

    except user_service.UserNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        ) from None

    return UserResponse.model_validate(user)


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    data: UpdateUserRequest,
    session: AsyncSession = Depends(get_session),
    claims: AccessClaims = Depends(current_user),
):
    try:
        return await user_service.update_user(
            session=session,
            claims=claims,
            user_id=user_id,
            data=data,
        )

    except user_service.UserEmailAlreadyExists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already exists",
        )

    except user_service.UserNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    except user_service.UserUpdateForbidden:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to update this user",
        )


@router.delete("/{user_id}")
async def delete_user(
    user_id: UUID,
    session: AsyncSession = Depends(get_session),
    claims: AccessClaims = Depends(current_user),
):
    try:
        return await user_service.delete_user(
            session=session,
            claims=claims,
            user_id=user_id,
        )

    except user_service.UserNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    except user_service.UserDeleteForbidden:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to delete this user",
        )    