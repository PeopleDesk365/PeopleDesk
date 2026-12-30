from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.deps import current_user
from app.permissions import permissions_for
from app.repositories.user import UserRepository
from app.schemas.auth import (
    LoginRequest,
    MeResponse,
    RefreshTokenRequest,
    SignupRequest,
    SignupResponse,
    TokenResponse,
)
from app.security import AccessClaims
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

Session = Annotated[AsyncSession, Depends(get_session)]


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"}
    )


@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(body: SignupRequest, session: Session) -> SignupResponse:
    try:
        user = await auth_service.signup(session, body)
    except auth_service.EmailTaken:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "An account with this email already exists"
        ) from None
    return SignupResponse.model_validate(user)


@router.post("/login")
async def login(body: LoginRequest, session: Session) -> TokenResponse:
    try:
        return await auth_service.login(session, body)
    except auth_service.InvalidCredentials:
        # One message for every failure: never says whether the email exists.
        raise _unauthorized("Email and password did not match") from None


@router.post("/refresh")
async def refresh(body: RefreshTokenRequest, session: Session) -> TokenResponse:
    try:
        return await auth_service.refresh(session, body.refresh_token.get_secret_value())
    except auth_service.InvalidRefreshToken:
        raise _unauthorized("Session expired, sign in again") from None


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(body: RefreshTokenRequest, session: Session) -> Response:
    # Needs only the refresh token, so a user whose access token expired can still log out.
    await auth_service.logout(session, body.refresh_token.get_secret_value())
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me")
async def me(
    claims: Annotated[AccessClaims, Depends(current_user)], session: Session
) -> MeResponse:
    user = await UserRepository(session).get(claims.user_id)
    if user is None or not user.is_active or user.org_id != claims.org_id:
        raise _unauthorized("Not authenticated")
    if user.role != claims.role:
        # The frontend retries /me once after refreshing a stale access token.
        raise _unauthorized("Role changed, refresh access token")
    return MeResponse(
        id=user.id,
        org_id=user.org_id,
        email=user.email,
        role=user.role,
        permissions=sorted(permissions_for(claims.role)),
        created_at=user.created_at,
        updated_at=user.updated_at,
    )
