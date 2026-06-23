from __future__ import annotations

from typing import Generic, TypeVar

from app.repositories.base.base import AbstractRepository
from app.repositories.base.crud import (
    CreateRepository,
    DeleteRepository,
    ReadRepository,
    UpdateRepository,
)

T = TypeVar("T")


class GenericRepository(
    CreateRepository[T],
    ReadRepository[T],
    UpdateRepository[T],
    DeleteRepository[T],
    AbstractRepository[T],
    Generic[T],
):
    """Full CRUD repository — most domain repositories inherit from this."""
