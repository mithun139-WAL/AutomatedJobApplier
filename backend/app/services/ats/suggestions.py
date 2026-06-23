from __future__ import annotations

import uuid

from app.domains.ats.models import ImprovementSuggestion
from app.services.base.service import AbstractService, ServiceResult


class ImprovementSuggestionService(AbstractService):
    """
    Manages AI-generated improvement suggestions for resume ATS scores.
    """

    async def create(
        self,
        iteration_id: uuid.UUID,
        category: str,
        priority: str,
        suggestion_text: str,
        target_section: str | None = None,
        target_keyword: str | None = None,
        expected_impact: str | None = None,
    ) -> ServiceResult[ImprovementSuggestion]:
        suggestion = ImprovementSuggestion(
            iteration_id=iteration_id,
            category=category,
            priority=priority,
            suggestion_text=suggestion_text,
            target_section=target_section,
            target_keyword=target_keyword,
            expected_impact=expected_impact,
        )
        await self._uow.improvement_suggestions.create(suggestion)
        return ServiceResult.ok(suggestion)

    async def list_unapplied(
        self, iteration_id: uuid.UUID
    ) -> ServiceResult:
        iteration = await self._uow.ats_iterations.get_suggestions(iteration_id, was_applied=False)
        if not iteration:
            return ServiceResult.fail("Iteration not found")
        return ServiceResult.ok(iteration.suggestions)

    async def mark_applied(
        self, suggestion_id: uuid.UUID, iteration_number: int
    ) -> ServiceResult:
        suggestion = await self._uow.improvement_suggestions.get_by_id(suggestion_id)
        if not suggestion:
            return ServiceResult.fail("Suggestion not found")
        suggestion.was_applied = True
        suggestion.applied_in_iteration = iteration_number
        return ServiceResult.ok(suggestion)

    async def bulk_create_from_ai(
        self,
        iteration_id: uuid.UUID,
        recommendations: list[dict],
    ) -> ServiceResult:
        created = []
        for rec in recommendations:
            suggestion = ImprovementSuggestion(
                iteration_id=iteration_id,
                category=rec.get("category", "general"),
                priority=rec.get("priority", "medium"),
                suggestion_text=rec.get("text", ""),
                target_section=rec.get("target_section"),
                target_keyword=rec.get("target_keyword"),
                expected_impact=rec.get("expected_impact"),
            )
            await self._uow.improvement_suggestions.create(suggestion)
            created.append(suggestion)
        return ServiceResult.ok(created)
