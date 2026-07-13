from __future__ import annotations

import logging
import uuid
from typing import Any

from app.ai.utils.tracking import track_agent_execution
from app.core.uow import UnitOfWork
from app.domains.resume.models import ResumeEmbedding, ResumeVersion
from app.schemas.ai.responses import (
    ExecutionMetadata,
    ResumeEvaluationResponse,
    ResumeTailorResponse,
)
from app.services.ai.errors import (
    AgentExecutionError,
    EmbeddingError,
    PersistenceError,
)
from app.services.base.service import AbstractService, ServiceResult

logger = logging.getLogger("app.services.resume_service")


class ResumeService(AbstractService):
    async def evaluate_resume(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        resume_version_id: uuid.UUID,
        iteration_number: int = 1,
        model_override: str | None = None,
    ) -> ServiceResult[ResumeEvaluationResponse]:
        resume_version = await self._uow.resume_versions.get_with_content(
            resume_version_id
        )
        if not resume_version:
            return ServiceResult.fail("Resume version not found")

        job = await self._uow.jobs.get_by_id(job_id)
        if not job:
            return ServiceResult.fail("Job not found")

        resume_content = resume_version.content_markdown or "No content"
        job_description = (
            job.description_md or job.description_raw or "No job description"
        )

        try:
            agent_result = await track_agent_execution(
                self._uow,
                "ats_evaluator",
                user_id,
                job_description=job_description,
                resume_content=resume_content,
                model_override=model_override,
            )
        except ValueError as e:
            return ServiceResult.fail(str(e))

        if not agent_result["success"]:
            raise AgentExecutionError("ats_evaluator", "ATS evaluation failed")

        data: dict[str, Any] = agent_result["data"] or {}

        ats_score_val = float(data.get("ats_score", 0))
        threshold_score = 85
        passed = ats_score_val >= threshold_score

        from app.domains.ats.models import ATSEvaluation

        evaluation = ATSEvaluation(
            user_id=user_id,
            job_id=job_id,
            resume_version_id=resume_version_id,
            iteration_number=iteration_number,
            ats_score=ats_score_val,
            keyword_match_score=float(data.get("keyword_match_score") or 0),
            format_score=float(data.get("format_score") or 0),
            relevance_score=float(data.get("relevance_score") or 0),
            matched_keywords=[],
            missing_keywords=[],
            strengths=data.get("strengths"),
            weaknesses=data.get("weaknesses"),
            recommendations=data.get("recommendations"),
            raw_llm_response=agent_result.get("data", {}).get("text", ""),
            model_used=agent_result["model"],
            passed_threshold=passed,
            threshold_score=threshold_score,
        )

        try:
            await self._uow.ats_evaluations.create(evaluation)
            await self._uow.resume_versions.update_ats_score(
                resume_version_id, ats_score_val
            )
        except Exception as e:
            raise PersistenceError("ATSEvaluation", str(e))

        return ServiceResult.ok(
            ResumeEvaluationResponse(
                evaluation_id=evaluation.id,
                ats_score=ats_score_val,
                keyword_match_score=float(data.get("keyword_match_score") or 0),
                format_score=float(data.get("format_score") or 0),
                relevance_score=float(data.get("relevance_score") or 0),
                strengths=data.get("strengths", []),
                weaknesses=data.get("weaknesses", []),
                recommendations=data.get("recommendations", []),
                passed_threshold=passed,
                execution=ExecutionMetadata(
                    provider="ai",
                    model=agent_result["model"],
                    latency_ms=agent_result["latency_ms"],
                    tokens_input=agent_result["tokens_input"],
                    tokens_output=agent_result["tokens_output"],
                    finish_reason=agent_result.get("finish_reason", ""),
                ),
            )
        )

    async def tailor_resume(
        self,
        user_id: uuid.UUID,
        master_resume_id: uuid.UUID,
        job_id: uuid.UUID,
        previous_score: int = 0,
        tailoring_notes: str = "",
        model_override: str | None = None,
    ) -> ServiceResult[ResumeTailorResponse]:
        master_resume = await self._uow.master_resumes.get_by_id(master_resume_id)
        if not master_resume:
            return ServiceResult.fail("Master resume not found")

        job = await self._uow.jobs.get_by_id(job_id)
        if not job:
            return ServiceResult.fail("Job not found")

        master_content = (
            master_resume.content_markdown or master_resume.raw_text or "No content"
        )
        job_description = (
            job.description_md or job.description_raw or "No job description"
        )

        try:
            agent_result = await track_agent_execution(
                self._uow,
                "resume_tailor",
                user_id,
                job_description=job_description,
                master_resume=master_content,
                previous_score=previous_score,
                tailoring_notes=tailoring_notes,
                model_override=model_override,
            )
        except ValueError as e:
            return ServiceResult.fail(str(e))

        if not agent_result["success"]:
            raise AgentExecutionError("resume_tailor", "Resume tailoring failed")

        data: dict[str, Any] = agent_result["data"] or {}

        try:
            version = await self._uow.resume_versions.create_version(
                master_resume_id, job_id
            )
            version.content_markdown = data.get("content_markdown", "")
            version.tailoring_notes = data.get("tailoring_notes", "")
            version.status = "draft"
        except Exception as e:
            raise PersistenceError("ResumeVersion", str(e))

        return ServiceResult.ok(
            ResumeTailorResponse(
                version_id=version.id,
                master_resume_id=master_resume_id,
                job_id=job_id,
                content_markdown=version.content_markdown or "",
                tailoring_notes=version.tailoring_notes or "",
                changes_made=data.get("changes_made", []),
                status=version.status,
                execution=ExecutionMetadata(
                    provider="ai",
                    model=agent_result["model"],
                    latency_ms=agent_result["latency_ms"],
                    tokens_input=agent_result["tokens_input"],
                    tokens_output=agent_result["tokens_output"],
                    finish_reason=agent_result.get("finish_reason", ""),
                ),
            )
        )

    async def generate_embedding(
        self,
        resume_version_id: uuid.UUID,
        embedding_model: str = "nomic-embed-text",
        qdrant_collection: str = "resumes_v1",
    ) -> ServiceResult[ResumeEmbedding]:
        version = await self._uow.resume_versions.get_with_content(resume_version_id)
        if not version:
            return ServiceResult.fail("Resume version not found")

        content = version.content_markdown or version.content_json or ""
        if not content:
            return ServiceResult.fail("No content to embed")

        try:
            from app.ai.providers.factory import ProviderFactory

            provider = ProviderFactory.get_default()
            embeddings = await provider.embed(str(content))
            if not embeddings:
                raise EmbeddingError(
                    provider.provider_name, "Embedding returned empty result"
                )
            vector = embeddings[0]
        except Exception as e:
            raise EmbeddingError("provider", str(e))

        import uuid as uuid_lib

        point_id = uuid_lib.uuid4()

        try:
            embedding_record = ResumeEmbedding(
                resume_version_id=resume_version_id,
                embedding_model=embedding_model,
                qdrant_collection=qdrant_collection,
                qdrant_point_id=point_id,
                embedding_dims=len(vector.vector),
            )
            await self._uow.resume_embeddings.create(embedding_record)
        except Exception as e:
            raise PersistenceError("ResumeEmbedding", str(e))

        return ServiceResult.ok(embedding_record)

    async def get_resume_list(
        self, user_id: uuid.UUID
    ) -> ServiceResult:
        from sqlalchemy.orm import selectinload
        from sqlalchemy import select
        from app.domains.resume.models import MasterResume

        stmt = (
            select(MasterResume)
            .options(selectinload(MasterResume.files))
            .where(
                MasterResume.user_id == user_id,
                MasterResume.deleted_at.is_(None),
            )
            .order_by(MasterResume.created_at.desc())
        )
        result = await self._uow.session.execute(stmt)
        resumes = list(result.unique().scalars().all())
        return ServiceResult.ok(resumes)

    async def get_resume_detail(
        self, resume_id: uuid.UUID, user_id: uuid.UUID
    ) -> ServiceResult:
        from sqlalchemy.orm import selectinload
        from sqlalchemy import select
        from app.domains.resume.models import MasterResume, ResumeVersion

        stmt = (
            select(MasterResume)
            .options(selectinload(MasterResume.files))
            .where(MasterResume.id == resume_id, MasterResume.deleted_at.is_(None))
        )
        result = await self._uow.session.execute(stmt)
        master = result.unique().scalar_one_or_none()

        if not master:
            return ServiceResult.fail("Resume not found")
        if master.user_id != user_id:
            return ServiceResult.fail("Not authorized")

        version_stmt = (
            select(ResumeVersion)
            .options(
                selectinload(ResumeVersion.skill_entries),
                selectinload(ResumeVersion.experience_entries),
                selectinload(ResumeVersion.education_entries),
                selectinload(ResumeVersion.projects),
            )
            .where(
                ResumeVersion.master_resume_id == resume_id,
                ResumeVersion.job_id.is_(None),
                ResumeVersion.deleted_at.is_(None),
            )
            .order_by(ResumeVersion.version_number.asc())
            .limit(1)
        )
        v_result = await self._uow.session.execute(version_stmt)
        base_version = v_result.unique().scalar_one_or_none()

        contact = {}
        if master.content_json and isinstance(master.content_json, dict):
            contact = master.content_json.get("contact", {})

        skills = []
        experience = []
        education = []
        projects = []
        base_version_id = None

        if base_version:
            base_version_id = base_version.id
            skills = sorted(base_version.skill_entries, key=lambda s: s.sort_order)
            experience = sorted(base_version.experience_entries, key=lambda e: e.sort_order)
            education = sorted(base_version.education_entries, key=lambda e: e.sort_order)
            projects = sorted(base_version.projects, key=lambda p: p.sort_order)

        from app.schemas.resume.resume import (
            MasterResumeDetailRead,
            ResumeFileRead,
            ResumeSkillRead,
            ResumeExperienceRead,
            ResumeEducationRead,
            ResumeProjectRead,
        )

        dto = MasterResumeDetailRead(
            id=master.id,
            user_id=master.user_id,
            name=master.name,
            is_default=master.is_default,
            parsing_status=master.parsing_status,
            parsed_at=master.parsed_at,
            created_at=master.created_at,
            updated_at=master.updated_at,
            files=[ResumeFileRead.model_validate(f) for f in master.files],
            base_version_id=base_version_id,
            skills=[ResumeSkillRead.model_validate(s) for s in skills],
            experience=[ResumeExperienceRead.model_validate(e) for e in experience],
            education=[ResumeEducationRead.model_validate(e) for e in education],
            projects=[ResumeProjectRead.model_validate(p) for p in projects],
            contact_name=contact.get("name"),
            contact_email=contact.get("email"),
            contact_phone=contact.get("phone"),
            contact_linkedin=contact.get("linkedin_url"),
            contact_github=contact.get("github_url"),
        )
        return ServiceResult.ok(dto)
