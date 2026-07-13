from __future__ import annotations

import logging
import uuid
from typing import Any

from app.ai.utils.tracking import track_agent_execution
from app.core.uow import UnitOfWork
from app.schemas.ai.responses import (
    ExecutionMetadata,
    JobMatchComponent,
    JobMatchResponse,
)
from app.services.ai.errors import AgentExecutionError, PersistenceError
from app.services.base.service import AbstractService, ServiceResult
from app.shared.enums import LLMProvider

logger = logging.getLogger("app.services.job_service")


class JobService(AbstractService):
    async def match_job(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        resume_version_id: uuid.UUID,
        model_override: str | None = None,
    ) -> ServiceResult[JobMatchResponse]:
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
                "job_matcher",
                user_id,
                job_description=job_description,
                resume_content=resume_content,
                model_override=model_override,
            )
        except ValueError as e:
            return ServiceResult.fail(str(e))

        if not agent_result["success"]:
            raise AgentExecutionError("job_matcher", "Job matching failed")

        data: dict[str, Any] = agent_result["data"] or {}
        score = float(data.get("match_score", 0))
        matched = data.get("matched_skills", [])
        missing = data.get("missing_skills", [])
        breakdown_raw = data.get("score_breakdown", {})

        breakdown = [
            JobMatchComponent(name=k, score=float(v))
            for k, v in breakdown_raw.items()
            if isinstance(v, (int, float))
        ]

        try:
            match = await self._uow.job_matches.upsert(
                user_id=user_id,
                job_id=job_id,
                resume_id=resume_version_id,
                score=score,
            )
            matched_skills_json = {
                "skills": matched,
                "missing": missing,
                "breakdown": breakdown_raw,
                "reasoning": data.get("reasoning", ""),
            }
            match.matched_skills = matched_skills_json
        except Exception as e:
            raise PersistenceError("JobMatch", str(e))

        return ServiceResult.ok(
            JobMatchResponse(
                match_id=match.id,
                job_id=job_id,
                match_score=score,
                matched_skills=matched,
                missing_skills=missing,
                reasoning=data.get("reasoning", ""),
                score_breakdown=breakdown,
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

    async def ingest_job(
        self,
        user_id: uuid.UUID,
        title: str,
        company_name: str,
        description: str,
        location: str | None = None,
        url: str | None = None,
        salary_min: float | None = None,
        salary_max: float | None = None,
        employment_type: str | None = None,
        work_mode: str | None = None,
        skills: list[str] | None = None,
    ) -> ServiceResult:
        from app.domains.jobs.models import Job
        from app.domains.jobs.models import Company

        company = await self._uow.companies.find_or_create(company_name)

        job_data: dict[str, Any] = {
            "user_id": user_id,
            "role_title": title,
            "company_name": company_name,
            "company_id": company.id,
            "description_raw": description,
            "description_md": description,
            "location": location or "",
            "source_url": url or "",
            "salary_min": salary_min,
            "salary_max": salary_max,
            "employment_type": employment_type or "",
            "work_mode": work_mode or "",
            "source": "manual",
        }

        try:
            created_ids, _ = await self._uow.jobs.store_batch([job_data])
            job = await self._uow.jobs.get_with_details(created_ids[0])
        except Exception as e:
            raise PersistenceError("Job", str(e))

        return ServiceResult.ok(job)

    async def generate_job_embedding(
        self,
        job_id: uuid.UUID,
        embedding_model: str = "nomic-embed-text",
        qdrant_collection: str = "jobs_v1",
    ) -> ServiceResult:
        job = await self._uow.jobs.get_by_id(job_id)
        if not job:
            return ServiceResult.fail("Job not found")

        content = (
            f"{job.role_title} {job.company_name} "
            f"{job.description_md or job.description_raw or ''}"
        ).strip()
        if not content:
            return ServiceResult.fail("No content to embed")

        try:
            from app.ai.providers.factory import ProviderFactory

            provider = ProviderFactory.get_default()
            embeddings = await provider.embed(content)
            if not embeddings:
                return ServiceResult.fail("Embedding returned empty result")
            vector = embeddings[0]
        except Exception as e:
            return ServiceResult.fail(f"Embedding failed: {e}")

        import uuid as uuid_lib

        point_id = uuid_lib.uuid4()

        try:
            from app.domains.resume.models import ResumeEmbedding

            embedding_record = ResumeEmbedding(
                resume_version_id=None,
                embedding_model=embedding_model,
                qdrant_collection=qdrant_collection,
                qdrant_point_id=point_id,
                embedding_dims=len(vector.vector),
            )
            await self._uow.resume_embeddings.create(embedding_record)
        except Exception as e:
            raise PersistenceError("JobEmbedding", str(e))

        return ServiceResult.ok(
            {
                "job_id": str(job_id),
                "point_id": str(point_id),
                "dimensions": len(vector.vector),
                "model": embedding_model,
            }
        )
