"""Authentication routes — register, login, logout, current user.

Issues a JWT both as a response body token (for API clients) and as a secure,
httpOnly, SameSite cookie (for browser flows).
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api_schemas import LoginRequest, RegisterRequest, TokenResponse
from db import User, get_session
from deps import get_current_user, new_id
from security import create_access_token, hash_password, verify_password
from settings import settings

router = APIRouter()


def _public_user(u: User) -> dict:
    return {"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role}


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.jwt_access_token_expire_minutes * 60,
        path="/",
    )


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(
    body: RegisterRequest,
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> TokenResponse:
    existing = await session.scalar(select(User).where(User.email == body.email))
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    user = User(
        id=new_id("user"),
        email=body.email,
        full_name=body.full_name,
        password_hash=hash_password(body.password),
        role="citizen",
    )
    session.add(user)
    await session.commit()
    token = create_access_token({"sub": user.id, "email": user.email, "role": user.role})
    _set_auth_cookie(response, token)
    return TokenResponse(access_token=token, user=_public_user(user))


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> TokenResponse:
    user = await session.scalar(select(User).where(User.email == body.email))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    token = create_access_token({"sub": user.id, "email": user.email, "role": user.role})
    _set_auth_cookie(response, token)
    return TokenResponse(access_token=token, user=_public_user(user))


@router.post("/logout")
async def logout(response: Response) -> dict:
    response.delete_cookie(settings.cookie_name, path="/")
    return {"ok": True}


@router.get("/me")
async def me(user: User = Depends(get_current_user)) -> dict:
    return _public_user(user)
