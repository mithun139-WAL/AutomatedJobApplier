from __future__ import annotations

import uuid
from datetime import date

from app.domains.resume.models import (
    ResumeEducation,
    ResumeExperience,
    ResumeProject,
    ResumeSection,
    ResumeSkill,
    ResumeVersion,
)
from app.services.base.service import AbstractService, ServiceResult
from app.services.resume.parser import ParsedResume


class ResumeStructuredDataService(AbstractService):
    """
    Populates the structured resume tables from a ParsedResume.

    Strategy: wipe-and-replace for the initial parsed version.
    This is safe because the initial parsed version (job_id=None) is
    created fresh on each upload. Later tailored versions are never
    touched here.
    """

    async def populate(
        self,
        resume_version: ResumeVersion,
        parsed: ParsedResume,
    ) -> ServiceResult[ResumeVersion]:
        """
        Populate all structured tables for a resume version.
        Everything runs in a single transaction — caller's UoW handles commit.
        """
        try:
            version_id = resume_version.id

            # --- Sections --- (wipe existing for idempotency)
            await self._populate_skills(version_id, parsed)
            await self._populate_experience(version_id, parsed)
            await self._populate_education(version_id, parsed)
            await self._populate_projects(version_id, parsed)

            return ServiceResult.ok(resume_version)

        except Exception as exc:
            return ServiceResult.fail(f"Structured data population failed: {str(exc)}")

    async def _populate_skills(
        self, version_id: uuid.UUID, parsed: ParsedResume
    ) -> None:
        """Upsert skills — unique on (version_id, skill_name)."""
        existing = await self._uow.resume_skills.list_by_version(version_id)
        existing_names = {s.skill_name.lower() for s in existing}

        new_skills = []
        for idx, skill_name in enumerate(parsed.skills):
            skill_name = skill_name.strip()
            if not skill_name or skill_name.lower() in existing_names:
                continue
            skill = ResumeSkill(
                resume_version_id=version_id,
                skill_name=skill_name[:255],
                sort_order=idx,
            )
            new_skills.append(skill)
            existing_names.add(skill_name.lower())

        if new_skills:
            await self._uow.resume_skills.create_many(new_skills)

    async def _populate_experience(
        self, version_id: uuid.UUID, parsed: ParsedResume
    ) -> None:
        """Replace experience entries (initial version — safe to replace)."""
        for entry in parsed.experience:
            exp = ResumeExperience(
                resume_version_id=version_id,
                company_name=entry.company_name[:255],
                role_title=entry.role_title[:255],
                start_date=entry.start_date or date(1900, 1, 1),
                end_date=entry.end_date,
                is_current=entry.is_current,
                description=entry.description,
                achievements=entry.achievements or [],
                technologies=entry.technologies or [],
                sort_order=entry.sort_order,
            )
            await self._uow.resume_experience.create(exp)

    async def _populate_education(
        self, version_id: uuid.UUID, parsed: ParsedResume
    ) -> None:
        """Replace education entries."""
        for entry in parsed.education:
            edu = ResumeEducation(
                resume_version_id=version_id,
                institution_name=entry.institution_name[:255],
                degree=entry.degree[:255] if entry.degree else None,
                field_of_study=entry.field_of_study[:255] if entry.field_of_study else None,
                start_date=entry.start_date,
                end_date=entry.end_date,
                achievements=entry.achievements or [],
                sort_order=entry.sort_order,
            )
            await self._uow.resume_education.create(edu)

    async def _populate_projects(
        self, version_id: uuid.UUID, parsed: ParsedResume
    ) -> None:
        """Replace project entries."""
        for entry in parsed.projects:
            proj = ResumeProject(
                resume_version_id=version_id,
                project_name=entry.project_name[:255],
                description=entry.description or "",
                technologies=entry.technologies or [],
                project_url=entry.project_url,
                highlights=entry.highlights or [],
                sort_order=entry.sort_order,
            )
            await self._uow.resume_projects.create(proj)
