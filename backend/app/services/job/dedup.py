from app.services.base.service import AbstractService, ServiceResult


class JobDeduplicationService(AbstractService):
    """Handles job deduplication logic."""

    async def mark_source_duplicates(
        self, source: str, external_ids: list[str]
    ) -> ServiceResult:
        count = await self._uow.jobs.mark_duplicates(source, external_ids)
        return ServiceResult.ok({"marked": count})
