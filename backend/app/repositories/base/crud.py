from __future__ import annotations

import uuid
from typing import Any, Generic, TypeVar

from sqlalchemy import Select, delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base import SoftDeleteMixin
from app.repositories.base.errors import EntityNotFoundError
from app.repositories.base.pagination import Page, PaginationParams

T = TypeVar("T")


class CreateRepository(Generic[T]):
    """Adds create and bulk_create operations."""

    model: type[T]
    session: AsyncSession

    async def create(self, model: T) -> T:
        self.session.add(model)
        return model

    async def create_many(self, models: list[T]) -> list[T]:
        self.session.add_all(models)
        return models


class ReadRepository(Generic[T]):
    """Provides read operations with filtering, pagination, and sorting."""

    model: type[T]
    session: AsyncSession

    async def get(self, id: uuid.UUID, include_deleted: bool = False) -> T | None:
        stmt = self._select_stmt(include_deleted=include_deleted)
        stmt = stmt.where(self._pk_col() == id)
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_by_id(self, id: uuid.UUID, include_deleted: bool = False) -> T | None:
        return await self.get(id, include_deleted=include_deleted)

    async def get_many(
        self, ids: list[uuid.UUID], include_deleted: bool = False
    ) -> list[T]:
        stmt = self._select_stmt(include_deleted=include_deleted)
        stmt = stmt.where(self._pk_col().in_(ids))
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def exists(self, id: uuid.UUID) -> bool:
        from sqlalchemy import exists as sa_exists, select

        stmt = sa_exists(
            select(self.model).where(
                self._pk_col() == id,
                self._deleted_at_col().is_(None)
                if self._has_soft_delete()
                else True,
            )
        ).select()
        result = await self.session.execute(stmt)
        return result.scalar() or False

    async def count(self) -> int:
        from sqlalchemy import func, select

        stmt = select(func.count()).select_from(self.model)
        if self._has_soft_delete():
            stmt = stmt.where(self._deleted_at_col().is_(None))
        result = await self.session.execute(stmt)
        return result.scalar() or 0

    async def list(
        self,
        pagination: PaginationParams | None = None,
        include_deleted: bool = False,
    ) -> Page[T]:
        from sqlalchemy import func, select

        pagination = pagination or PaginationParams()

        count_stmt = select(func.count()).select_from(self.model)
        data_stmt = self._select_stmt(include_deleted=include_deleted)

        if self._has_soft_delete() and not include_deleted:
            count_stmt = count_stmt.where(self._deleted_at_col().is_(None))

        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar() or 0

        data_stmt = data_stmt.offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(data_stmt)
        items = list(result.unique().scalars().all())

        return Page.from_items(items, total, pagination)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _select_stmt(self, *, include_deleted: bool = False) -> Select:
        from sqlalchemy import select

        stmt = select(self.model)
        if self._has_soft_delete() and not include_deleted:
            stmt = stmt.where(self._deleted_at_col().is_(None))
        return stmt

    def _pk_col(self):
        return self.model.__table__.primary_key.columns.values()[0]

    def _has_soft_delete(self) -> bool:
        return hasattr(self.model, "deleted_at")

    def _deleted_at_col(self):
        return self.model.deleted_at


class UpdateRepository(Generic[T]):
    """Provides update operations."""

    model: type[T]
    session: AsyncSession

    async def update(self, model: T) -> T:
        self.session.add(model)
        return model

    async def update_many(self, models: list[T]) -> list[T]:
        self.session.add_all(models)
        return models

    async def update_fields(
        self, id: uuid.UUID, fields: dict[str, Any]
    ) -> T | None:
        from sqlalchemy import select

        stmt = select(self.model).where(self._pk_col() == id)
        if self._has_soft_delete():
            stmt = stmt.where(self._deleted_at_col().is_(None))
        result = await self.session.execute(stmt)
        instance = result.unique().scalar_one_or_none()
        if instance is None:
            return None
        for key, value in fields.items():
            setattr(instance, key, value)
        return instance

    def _pk_col(self):
        return self.model.__table__.primary_key.columns.values()[0]

    def _has_soft_delete(self) -> bool:
        return hasattr(self.model, "deleted_at")

    def _deleted_at_col(self):
        return self.model.deleted_at


class DeleteRepository(Generic[T]):
    """Provides soft and hard delete operations."""

    model: type[T]
    session: AsyncSession

    async def soft_delete(self, id: uuid.UUID) -> bool:
        from datetime import datetime, timezone

        if not self._has_soft_delete():
            return await self.hard_delete(id)
        stmt = (
            update(self.model)
            .where(self._pk_col() == id, self._deleted_at_col().is_(None))
            .values(deleted_at=datetime.now(timezone.utc))
        )
        result = await self.session.execute(stmt)
        return result.rowcount > 0

    async def soft_delete_many(self, ids: list[uuid.UUID]) -> int:
        from datetime import datetime, timezone

        if not self._has_soft_delete():
            return await self.hard_delete_many(ids)
        stmt = (
            update(self.model)
            .where(self._pk_col().in_(ids), self._deleted_at_col().is_(None))
            .values(deleted_at=datetime.now(timezone.utc))
        )
        result = await self.session.execute(stmt)
        return result.rowcount

    async def hard_delete(self, id: uuid.UUID) -> bool:
        stmt = delete(self.model).where(self._pk_col() == id)
        result = await self.session.execute(stmt)
        return result.rowcount > 0

    async def hard_delete_many(self, ids: list[uuid.UUID]) -> int:
        stmt = delete(self.model).where(self._pk_col().in_(ids))
        result = await self.session.execute(stmt)
        return result.rowcount

    async def restore(self, id: uuid.UUID) -> bool:
        if not self._has_soft_delete():
            return False
        stmt = (
            update(self.model)
            .where(self._pk_col() == id)
            .values(deleted_at=None)
        )
        result = await self.session.execute(stmt)
        return result.rowcount > 0

    def _pk_col(self):
        return self.model.__table__.primary_key.columns.values()[0]

    def _has_soft_delete(self) -> bool:
        return hasattr(self.model, "deleted_at")

    def _deleted_at_col(self):
        return self.model.deleted_at
