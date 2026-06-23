from __future__ import annotations

import uuid

from app.services.base.errors import ValidationError
from app.services.base.service import AbstractService, ServiceResult


class UserPreferencesService(AbstractService):
    """Behavioral configuration for automation."""

    async def get_preferences(self, user_id: uuid.UUID) -> ServiceResult:
        prefs = await self._uow.preferences.get_by_user_id(user_id)
        if not prefs:
            return ServiceResult.fail("Preferences not found")
        return ServiceResult.ok(prefs)

    async def update_ats_threshold(
        self, user_id: uuid.UUID, min_score: int
    ) -> ServiceResult:
        if min_score < 50 or min_score > 100:
            return ServiceResult.fail("ATS threshold must be between 50 and 100")
        prefs = await self._uow.preferences.upsert(
            user_id, {"min_ats_score": min_score}
        )
        return ServiceResult.ok(prefs)

    async def set_auto_apply(
        self, user_id: uuid.UUID, enabled: bool
    ) -> ServiceResult:
        prefs = await self._uow.preferences.upsert(
            user_id, {"auto_apply_enabled": enabled}
        )
        return ServiceResult.ok(prefs)

    async def blacklist_company(
        self, user_id: uuid.UUID, company_id: uuid.UUID, reason: str | None = None
    ) -> ServiceResult:
        from app.domains.identity.models import UserBlacklistedCompany

        already = await self._uow.user_blacklisted_companies.is_blacklisted(
            user_id, company_id
        )
        if already:
            return ServiceResult.fail("Company already blacklisted")

        entry = UserBlacklistedCompany(
            user_id=user_id, company_id=company_id, reason=reason
        )
        await self._uow.user_blacklisted_companies.create(entry)
        return ServiceResult.ok(entry)

    async def unblacklist_company(
        self, user_id: uuid.UUID, company_id: uuid.UUID
    ) -> ServiceResult:
        removed = await self._uow.user_blacklisted_companies.remove(
            user_id, company_id
        )
        if not removed:
            return ServiceResult.fail("Company not in blacklist")
        return ServiceResult.ok()
