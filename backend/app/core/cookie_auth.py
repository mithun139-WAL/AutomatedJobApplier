from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, create_refresh_token, decode_token
from app.database import get_db
from app.domains.identity.models import User
from app.repositories.identity.user import UserRepository
from app.config import settings

_bearer = HTTPBearer(auto_error=False)

ACCESS_TOKEN_COOKIE = "access_token"
REFRESH_TOKEN_COOKIE = "refresh_token"


def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    secure = settings.ENVIRONMENT == "production"
    domain = None

    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE,
        value=access_token,
        httponly=True,
        secure=secure,
        samesite="lax" if not secure else "strict",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
        domain=domain,
    )
    response.set_cookie(
        key=REFRESH_TOKEN_COOKIE,
        value=refresh_token,
        httponly=True,
        secure=secure,
        samesite="lax" if not secure else "strict",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/api/v1/auth/refresh",
        domain=domain,
    )


def clear_auth_cookies(response: Response) -> None:
    secure = settings.ENVIRONMENT == "production"
    response.delete_cookie(
        key=ACCESS_TOKEN_COOKIE,
        path="/",
        secure=secure,
        samesite="lax" if not secure else "strict",
    )
    response.delete_cookie(
        key=REFRESH_TOKEN_COOKIE,
        path="/api/v1/auth/refresh",
        secure=secure,
        samesite="lax" if not secure else "strict",
    )


def _extract_token_from_cookies(
    access_token: str | None = Cookie(default=None),
    refresh_token: str | None = Cookie(default=None),
) -> tuple[str | None, str | None]:
    return access_token, refresh_token


def _extract_token_from_header(
    credentials: HTTPAuthorizationCredentials | None = None,
) -> str | None:
    if credentials:
        return credentials.credentials
    return None


async def get_token_from_request(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> str | None:
    token = _extract_token_from_header(credentials)
    if token:
        return token
    token = request.cookies.get(ACCESS_TOKEN_COOKIE)
    if token:
        return token
    return None


async def get_current_user_cookie(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> User:
    token = await get_token_from_request(request, credentials)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    payload = decode_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    sub = payload.get("sub")
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    try:
        user_id = uuid.UUID(sub)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        ) from None
    repo = UserRepository(db)
    user = await repo.get(user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    request.state.user_id = str(user.id)
    return user


async def get_optional_user_cookie(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> User | None:
    token = await get_token_from_request(request, credentials)
    if not token:
        return None
    payload = decode_token(token)
    if not payload:
        return None
    sub = payload.get("sub")
    if not sub:
        return None
    try:
        user_id = uuid.UUID(sub)
    except ValueError:
        return None
    repo = UserRepository(db)
    user = await repo.get(user_id)
    if user:
        request.state.user_id = str(user.id)
    return user


CurrentUserCookie = Annotated[User, Depends(get_current_user_cookie)]
OptionalUserCookie = Annotated[User | None, Depends(get_optional_user_cookie)]
