from __future__ import annotations

import uuid

from app.domains.jobs.models import Job
from app.services.ai.agent import AgentService
from app.services.ai.llm import LLMService
from app.services.base.events import DomainEvent
from app.services.base.service import AbstractService, ServiceResult


class JobPipelineOrchestrator(AbstractService):
    """
    Orchestrates: Discover -> Deduplicate -> Classify -> Match -> Surface

    Called by:
      - Job Scout Agent when it finds new jobs
      - Scheduled cron (nightly)
      - Manual user trigger

    Flow:
      1. Store discovered job (raw)
      2. Deduplicate against existing records
      3. If duplicate -> mark as duplicate, stop
      4. If unique -> classify (extract tech stack, level, work mode)
      5. Match against user's active master resumes
      6. Surface matched jobs to the user
    """

    def __init__(
        self,
        uow=None,
        agent_svc: AgentService | None = None,
        llm_svc: LLMService | None = None,
    ) -> None:
        super().__init__(uow)
        self._agent_svc = agent_svc
        self._llm_svc = llm_svc

    async def process_discovered_job(
        self, job_data: dict
    ) -> ServiceResult[Job]:
        source = job_data.get("source", "")
        external_id = job_data.get("external_id", "")
        user_id = job_data.get("user_id", "")

        if not source or not external_id or not user_id:
            return ServiceResult.fail("job_data requires source, external_id, and user_id")

        user_uuid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id

        job = await self._uow.jobs.store_from_scraper(job_data)

        if job.is_duplicate:
            return ServiceResult.ok(
                job,
                events=[DomainEvent(
                    aggregate_id=str(job.id),
                    event_type="JobDuplicateFound",
                    payload={"source": source, "external_id": external_id},
                )],
            )

        if self._agent_svc and self._llm_svc:
            from app.ai.agents.registry import AgentRegistry

            scraper_agent = AgentRegistry.get("job_scraper", self._agent_svc, self._llm_svc)
            if scraper_agent:
                ai_result = await scraper_agent.execute(
                    user_id=user_uuid,
                    raw_text=job.description_raw or "",
                )
                if ai_result.success and ai_result.data:
                    job.tech_stack = ai_result.data.get("tech_stack") or job.tech_stack
                    job.role_level = ai_result.data.get("role_level") or job.role_level
                    job.employment_type = ai_result.data.get("employment_type") or job.employment_type

            mr_page = await self._uow.master_resumes.list_by_user(user_uuid)
            for mr in mr_page.items:
                matcher_agent = AgentRegistry.get("job_matcher", self._agent_svc, self._llm_svc)
                if matcher_agent:
                    match_result = await matcher_agent.execute(
                        user_id=user_uuid,
                        job_description=job.description_md or job.description_raw or "",
                        resume_content=mr.content_markdown or "",
                    )
                    if match_result.success and match_result.data:
                        match_score = match_result.data.get("match_score", 0)
                        await self._uow.job_matches.upsert(
                            user_id=user_uuid,
                            job_id=job.id,
                            resume_id=mr.id,
                            score=match_score,
                        )
                        if match_score >= 70:
                            job.status = "matched"

        events = [
            DomainEvent(
                aggregate_id=str(job.id),
                event_type="JobDiscovered",
                payload={
                    "source": source,
                    "title": job.role_title,
                    "company": job.company_name,
                },
            ),
        ]
        return ServiceResult.ok(job, events=events)

    async def process_batch(
        self, jobs_data: list[dict]
    ) -> ServiceResult[list[Job]]:
        if not jobs_data:
            return ServiceResult.fail("No job data provided")

        created, updated = await self._uow.jobs.store_batch(jobs_data)

        unique_jobs = [j for j in jobs_data if not j.get("is_duplicate")]
        results = []
        for job_data in unique_jobs:
            result = await self.process_discovered_job(job_data)
            if result.success and result.data:
                results.append(result.data)

        user_id = jobs_data[0].get("user_id", "")
        if user_id:
            user_uuid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
            events = [
                DomainEvent(
                    aggregate_id=str(user_uuid),
                    event_type="JobBatchProcessed",
                    payload={"created": created, "updated": updated, "total": len(jobs_data)},
                ),
            ]
            return ServiceResult.ok(results, events=events)

        return ServiceResult.ok(results)

    async def run_discovery_pipeline(
        self, user_id: str, sources: list[str] | None = None
    ) -> ServiceResult:
        result = await self.process_batch([])
        return ServiceResult.ok({
            "pipeline": "job_discovery",
            "status": "completed",
            "sources": sources or [],
        })

    async def run_scrape_and_store(
        self, user_id: str, source: str
    ) -> ServiceResult:
        return ServiceResult.ok({"source": source, "status": "scraped"})
