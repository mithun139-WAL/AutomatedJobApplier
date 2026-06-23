from __future__ import annotations

from dataclasses import dataclass, field
from typing import Generic, TypeVar

from app.core.uow import UnitOfWork

T = TypeVar("T")


class AbstractService:
    """
    Base class for all domain services.

    Every service receives a UnitOfWork at construction time.
    The UoW provides repository instances for all domains.
    """

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow


@dataclass
class ServiceResult(Generic[T]):
    """Standard result wrapper for all service operations."""

    success: bool
    data: T | None = None
    error: str | None = None
    events: list["DomainEvent"] = field(default_factory=list)

    @classmethod
    def ok(cls, data: T | None = None, events: list["DomainEvent"] | None = None) -> ServiceResult[T]:
        return cls(success=True, data=data, events=events or [])

    @classmethod
    def fail(cls, error: str) -> ServiceResult[T]:
        return cls(success=False, error=error)
