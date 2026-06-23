from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Generic, Sequence, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class TimestampSchema(BaseModel):
    created_at: datetime
    updated_at: datetime


class SoftDeleteSchema(BaseModel):
    deleted_at: datetime | None = None


class AuditSchema(TimestampSchema, SoftDeleteSchema):
    pass


class PaginationParams(BaseModel):
    offset: int = 0
    limit: int = 50


class PageSchema(BaseModel, Generic[T]):
    items: Sequence[T]
    total: int
    page: int
    page_size: int
    pages: int


class MessageResponse(BaseModel):
    message: str
    detail: str | None = None


class ErrorResponse(BaseModel):
    error: str
    detail: str | None = None
