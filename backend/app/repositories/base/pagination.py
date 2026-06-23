from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Generic, Sequence, TypeVar

T = TypeVar("T")


@dataclass
class PaginationParams:
    """Standard offset/limit pagination."""

    offset: int = 0
    limit: int = 50

    def __post_init__(self) -> None:
        if self.offset < 0:
            raise ValueError("offset must be >= 0")
        if self.limit < 1:
            raise ValueError("limit must be >= 1")
        if self.limit > 100:
            raise ValueError("limit must be <= 100")


@dataclass
class Page(Generic[T]):
    """A page of results with metadata."""

    items: Sequence[T]
    total: int
    page: int
    page_size: int
    pages: int

    @classmethod
    def from_items(
        cls,
        items: Sequence[T],
        total: int,
        pagination: PaginationParams,
    ) -> Page[T]:
        page = (pagination.offset // pagination.limit) + 1
        pages = max(1, math.ceil(total / pagination.limit))
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=pagination.limit,
            pages=pages,
        )


@dataclass
class CursorPaginationParams:
    """Cursor-based pagination for infinite scroll / real-time feeds."""

    cursor: str | None = None
    limit: int = 50

    def __post_init__(self) -> None:
        if self.limit < 1:
            raise ValueError("limit must be >= 1")
        if self.limit > 100:
            raise ValueError("limit must be <= 100")


@dataclass
class CursorPage(Generic[T]):
    """A page of results with a cursor for the next page."""

    items: Sequence[T]
    next_cursor: str | None
    has_next: bool
