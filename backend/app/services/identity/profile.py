from __future__ import annotations

import uuid

from app.domains.identity.models import UserProfile
from app.services.base.events import DomainEvent
from app.services.base.service import AbstractService, ServiceResult


class UserProfileService(AbstractService):
    """Professional profile management."""

    async def get_profile(self, user_id: uuid.UUID) -> ServiceResult[UserProfile]:
        profile = await self._uow.profiles.get_by_user_id(user_id)
        if not profile:
            return ServiceResult.fail("Profile not found")
        return ServiceResult.ok(profile)

    async def update_profile(
        self,
        user_id: uuid.UUID,
        updates: dict,
    ) -> ServiceResult[UserProfile]:
        profile = await self._uow.profiles.upsert(user_id, updates)
        event = DomainEvent(
            aggregate_id=str(user_id),
            event_type="ProfileUpdated",
            payload={},
        )
        return ServiceResult.ok(profile, events=[event])

    async def calculate_completeness(
        self, user_id: uuid.UUID
    ) -> ServiceResult[dict]:
        profile = await self._uow.profiles.get_by_user_id(user_id)
        if not profile:
            return ServiceResult.fail("Profile not found")

        fields = {
            "headline": profile.headline,
            "bio": profile.bio,
            "location": profile.location,
            "target_role": profile.target_role,
            "years_of_experience": profile.years_of_experience,
            "skills": profile.skills,
        }
        filled = sum(1 for v in fields.values() if v)
        total = len(fields)
        completeness = int((filled / total) * 100)
        missing = [k for k, v in fields.items() if not v]

        return ServiceResult.ok({
            "completeness": completeness,
            "missing_fields": missing,
        })
