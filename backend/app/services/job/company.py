from app.services.base.service import AbstractService, ServiceResult


class CompanyService(AbstractService):
    """Manages company records."""

    async def find_or_create(self, name: str) -> ServiceResult:
        company = await self._uow.companies.find_or_create(name)
        return ServiceResult.ok(company)

    async def search(self, query: str, limit: int = 10) -> ServiceResult:
        companies = await self._uow.companies.search(query, limit)
        return ServiceResult.ok(companies)
