from sqlalchemy import func, select

from app.domains.jobs.models import Company
from app.repositories.base.generic import GenericRepository


class CompanyRepository(GenericRepository[Company]):
    """Normalized company records with deduplication."""

    model = Company

    async def find_or_create(self, name: str) -> Company:
        normalized = name.strip().lower()
        stmt = select(Company).where(
            Company.normalized_name == normalized,
            Company.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        existing = result.unique().scalar_one_or_none()
        if existing:
            return existing
        company = Company(name=name.strip(), normalized_name=normalized)
        self.session.add(company)
        return company

    async def search(self, query: str, limit: int = 10) -> list[Company]:
        stmt = (
            select(Company)
            .where(
                func.similarity(Company.name, query) > 0.3,
                Company.deleted_at.is_(None),
            )
            .order_by(func.similarity(Company.name, query).desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def merge_duplicates(
        self, canonical_id, duplicate_ids: list
    ) -> int:
        from uuid import UUID

        from sqlalchemy import update

        updated = 0
        for dup_id in duplicate_ids:
            stmt = (
                update(Company)
                .where(Company.id == dup_id)
                .values(deleted_at=func.now())
            )
            result = await self.session.execute(stmt)
            updated += result.rowcount
        return updated
