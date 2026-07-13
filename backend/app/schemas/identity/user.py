from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    email: str
    password: str
    full_name: str | None = None


class UserUpdate(BaseModel):
    full_name: str | None = None
    avatar_url: str | None = None
    locale: str | None = None


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str | None = None
    avatar_url: str | None = None
    is_active: bool
    is_verified: bool
    is_superuser: bool
    last_login_at: datetime | None = None
    locale: str
    created_at: datetime
    updated_at: datetime


class UserProfileUpdate(BaseModel):
    headline: str | None = None
    bio: str | None = None
    location: str | None = None
    target_role: str | None = None
    target_industries: list[str] | None = None
    target_locations: list[str] | None = None
    years_of_experience: int | None = None
    current_company: str | None = None
    current_role: str | None = None
    linkedin_url: str | None = None
    github_url: str | None = None
    portfolio_url: str | None = None
    skills: list[str] | None = None


class UserProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    headline: str | None = None
    bio: str | None = None
    location: str | None = None
    target_role: str | None = None
    target_industries: list[str] | None = None
    target_locations: list[str] | None = None
    years_of_experience: int | None = None
    current_company: str | None = None
    current_role: str | None = None
    linkedin_url: str | None = None
    github_url: str | None = None
    portfolio_url: str | None = None
    skills: list[str] | None = None
    created_at: datetime
    updated_at: datetime


class UserPreferencesUpdate(BaseModel):
    job_alert_frequency: str | None = None
    min_ats_score: int | None = None
    auto_apply_enabled: bool | None = None
    max_daily_applications: int | None = None
    preferred_job_types: list[str] | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    notification_channels: dict | None = None


class UserPreferencesRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    job_alert_frequency: str
    min_ats_score: int
    auto_apply_enabled: bool
    max_daily_applications: int
    preferred_job_types: list[str] | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    notification_channels: dict
    created_at: datetime
    updated_at: datetime


class UserSkillCreate(BaseModel):
    skill_name: str
    proficiency: str | None = None
    years_used: int | None = None
    is_top_skill: bool = False


class UserSkillRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    skill_name: str
    proficiency: str | None = None
    years_used: int | None = None
    is_top_skill: bool


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenRead(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserRead


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutResponse(BaseModel):
    message: str
    success: bool = True


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    password: str
