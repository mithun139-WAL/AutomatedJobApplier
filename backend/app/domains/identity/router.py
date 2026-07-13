from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Response, status

from app.core.auth import CurrentUser, get_current_user
from app.core.cookie_auth import (
    clear_auth_cookies,
    get_current_user_cookie,
    set_auth_cookies,
)
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.core.uow import UnitOfWork
from app.schemas.identity.user import (
    LoginRequest,
    RefreshRequest,
    TokenRead,
    UserCreate,
    UserPreferencesRead,
    UserPreferencesUpdate,
    UserProfileRead,
    UserProfileUpdate,
    UserRead,
    UserSkillCreate,
    UserSkillRead,
    UserUpdate,
    LogoutResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from app.services.identity import UserPreferencesService, UserProfileService, UserService
from app.shared.dependencies import DBSession

router = APIRouter(prefix="/auth")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


@router.post("/sign-up", response_model=UserRead, status_code=201)
async def register(body: UserCreate, db: DBSession):
    uow = await _get_uow(db)
    service = UserService(uow)
    result = await service.create_user(body.email, body.password, body.full_name)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/verify-email")
async def verify_email(token: str, db: DBSession):
    uow = await _get_uow(db)
    service = UserService(uow)
    result = await service.verify_email_from_token(token)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return {"message": "Email verified successfully. You can now log in."}


@router.post("/forgot-password", status_code=200)
async def forgot_password(body: ForgotPasswordRequest, db: DBSession):
    uow = await _get_uow(db)
    service = UserService(uow)
    result = await service.forgot_password(body.email)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return {"message": "Password reset email sent if the account exists."}


@router.post("/reset-password", status_code=200)
async def reset_password(body: ResetPasswordRequest, db: DBSession):
    uow = await _get_uow(db)
    service = UserService(uow)
    result = await service.reset_password(body.token, body.password)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return {"message": "Password has been reset successfully."}


@router.post("/login", response_model=TokenRead)
async def login(body: LoginRequest, response: Response, db: DBSession):
    uow = await _get_uow(db)
    service = UserService(uow)
    result = await service.authenticate(body.email, body.password)
    if not result.success:
        raise HTTPException(status_code=401, detail=result.error)
    user = result.data
    access_token = create_access_token(subject=str(user.id))
    refresh_token = create_refresh_token(subject=str(user.id))

    set_auth_cookies(response, access_token, refresh_token)

    return TokenRead(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserRead.model_validate(user),
    )


@router.post("/refresh", response_model=TokenRead)
async def refresh(body: RefreshRequest, response: Response, db: DBSession):
    payload = decode_token(body.refresh_token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    sub = payload.get("sub")
    if not sub or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    try:
        user_id = uuid.UUID(sub)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid refresh token") from None
    uow = await _get_uow(db)
    service = UserService(uow)
    result = await service.get_user(user_id)
    if not result.success:
        raise HTTPException(status_code=401, detail="User not found")
    user = result.data
    access_token = create_access_token(subject=str(user.id))
    refresh_token = create_refresh_token(subject=str(user.id))

    set_auth_cookies(response, access_token, refresh_token)

    return TokenRead(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserRead.model_validate(user),
    )


@router.post("/logout", response_model=LogoutResponse)
async def logout(response: Response):
    clear_auth_cookies(response)
    return LogoutResponse(message="Logged out successfully")


@router.get("/me", response_model=UserRead)
async def get_me(current_user: CurrentUser):
    return current_user


@router.get("/users/{user_id}", response_model=UserRead)
async def get_user(
    user_id: uuid.UUID,
    current_user: CurrentUser,
    db: DBSession,
):
    if str(current_user.id) != str(user_id) and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you can only view your own profile",
        )
    uow = await _get_uow(db)
    service = UserService(uow)
    result = await service.get_user(user_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data


@router.put("/users/{user_id}", response_model=UserRead)
async def update_user(
    user_id: uuid.UUID,
    body: UserUpdate,
    current_user: CurrentUser,
    db: DBSession,
):
    if str(current_user.id) != str(user_id) and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you can only update your own profile",
        )
    uow = await _get_uow(db)
    service = UserService(uow)
    result = await service.get_user(user_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    user = result.data
    updates = body.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(user, key, value)
    return user


@router.delete("/users/{user_id}", status_code=204)
async def deactivate_user(
    user_id: uuid.UUID,
    current_user: CurrentUser,
    db: DBSession,
):
    if str(current_user.id) != str(user_id) and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you can only deactivate your own account",
        )
    uow = await _get_uow(db)
    service = UserService(uow)
    result = await service.deactivate(user_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)


@router.get("/users/{user_id}/profile", response_model=UserProfileRead)
async def get_profile(
    user_id: uuid.UUID,
    current_user: CurrentUser,
    db: DBSession,
):
    if str(current_user.id) != str(user_id) and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you can only view your own profile",
        )
    uow = await _get_uow(db)
    service = UserProfileService(uow)
    result = await service.get_profile(user_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data


@router.put("/users/{user_id}/profile", response_model=UserProfileRead)
async def update_profile(
    user_id: uuid.UUID,
    body: UserProfileUpdate,
    current_user: CurrentUser,
    db: DBSession,
):
    if str(current_user.id) != str(user_id) and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you can only update your own profile",
        )
    uow = await _get_uow(db)
    service = UserProfileService(uow)
    updates = body.model_dump(exclude_unset=True)
    result = await service.update_profile(user_id, updates)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/users/{user_id}/preferences", response_model=UserPreferencesRead)
async def get_preferences(
    user_id: uuid.UUID,
    current_user: CurrentUser,
    db: DBSession,
):
    if str(current_user.id) != str(user_id) and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you can only view your own preferences",
        )
    uow = await _get_uow(db)
    service = UserPreferencesService(uow)
    result = await service.get_preferences(user_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data


@router.put("/users/{user_id}/preferences", response_model=UserPreferencesRead)
async def update_preferences(
    user_id: uuid.UUID,
    body: UserPreferencesUpdate,
    current_user: CurrentUser,
    db: DBSession,
):
    if str(current_user.id) != str(user_id) and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you can only update your own preferences",
        )
    uow = await _get_uow(db)
    updates = body.model_dump(exclude_unset=True)
    prefs = await uow.preferences.upsert(user_id, updates)
    return prefs


@router.post("/users/{user_id}/skills", response_model=UserSkillRead, status_code=201)
async def add_skill(
    user_id: uuid.UUID,
    body: UserSkillCreate,
    current_user: CurrentUser,
    db: DBSession,
):
    if str(current_user.id) != str(user_id) and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you can only manage your own skills",
        )
    from app.domains.identity.models import UserSkill

    uow = await _get_uow(db)
    skill = UserSkill(user_id=user_id, **body.model_dump())
    await uow.user_skills.create(skill)
    return skill
