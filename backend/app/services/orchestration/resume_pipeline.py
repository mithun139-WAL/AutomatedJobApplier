from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.domains.resume.models import MasterResume, ResumeVersion
from app.services.ai.agent import AgentService
from app.services.ai.llm import LLMService
from app.services.base.events import DomainEvent
from app.services.base.service import AbstractService, ServiceResult


class ResumePipelineOrchestrator(AbstractService):
    """
    Orchestrates: Parse -> Structure -> Embed -> Tailor -> Evaluate -> Approve

    Called by:
      - User uploads a new resume
      - User initiates tailoring for a specific job
      - Optimization loop requests a new iteration

    Flow:
      1. Master resume uploaded -> parse into structured JSON
      2. Structured content stored in normalized tables
      3. (Optional) Embed resume content for semantic search
      4. When tailoring: create new ResumeVersion for a specific job
      5. Trigger ATS evaluation
      6. If score >= threshold -> auto-approve
      7. If score < threshold -> iterate (via optimization loop)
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

    async def process_upload(
        self,
        user_id: uuid.UUID,
        name: str,
        content_markdown: str | None = None,
        content_json: dict | None = None,
    ) -> ServiceResult[MasterResume]:
        master = MasterResume(
            user_id=user_id,
            name=name,
            content_markdown=content_markdown,
            content_json=content_json,
            parsing_status="completed",
            parsed_at=datetime.now(timezone.utc),
        )
        existing_page = await self._uow.master_resumes.list_by_user(user_id)
        if existing_page.total == 0:
            master.is_default = True

        await self._uow.master_resumes.create(master)

        events = [
            DomainEvent(
                aggregate_id=str(master.id),
                event_type="MasterResumeCreated",
                payload={"user_id": str(user_id), "name": name},
            ),
        ]
        return ServiceResult.ok(master, events=events)

    async def process_tailor(
        self,
        user_id: uuid.UUID,
        master_resume_id: uuid.UUID,
        job_id: uuid.UUID,
        target_score: int = 85,
        max_iterations: int = 3,
    ) -> ServiceResult[ResumeVersion]:
        master = await self._uow.master_resumes.get(master_resume_id)
        if not master:
            return ServiceResult.fail("Master resume not found")

        job = await self._uow.jobs.get(job_id)
        if not job:
            return ServiceResult.fail("Job not found")

        if not self._agent_svc or not self._llm_svc:
            return ServiceResult.fail("AI services not configured; cannot tailor resume")

        from app.ai.agents.registry import AgentRegistry

        ats_optimization_run = await self._uow.ats_optimization_runs.create_run(
            user_id=user_id,
            master_resume_id=master_resume_id,
            job_id=job_id,
            max_iterations=max_iterations,
            target_score=target_score,
        )
        ats_optimization_run.started_at = datetime.now(timezone.utc)

        best_version: ResumeVersion | None = None
        best_score: float = 0.0
        iterations_completed = 0
        previous_score = 0
        tailoring_notes = ""

        for iteration in range(1, max_iterations + 1):
            iterations_completed = iteration

            version = await self._uow.resume_versions.create_version(
                master_resume_id=master_resume_id,
                job_id=job_id,
            )
            version.status = "tailoring"

            tailor_agent = AgentRegistry.get("resume_tailor", self._agent_svc, self._llm_svc)
            if not tailor_agent:
                return ServiceResult.fail("Resume tailor agent not found")

            tailor_result = await tailor_agent.execute(
                user_id=user_id,
                job_description=job.description_md or job.description_raw or "",
                master_resume=master.content_markdown or "",
                previous_score=previous_score,
                tailoring_notes=tailoring_notes,
            )
            if not tailor_result.success:
                version.status = "failed"
                return ServiceResult.fail(f"Tailoring failed: {tailor_result.error}")

            version.content_markdown = (
                tailor_result.data.get("content_markdown") if tailor_result.data else None
            ) or tailor_result.text
            version.tailoring_notes = (
                tailor_result.data.get("tailoring_notes") if tailor_result.data else None
            )
            version.status = "ats_pending"

            eval_agent = AgentRegistry.get("ats_evaluator", self._agent_svc, self._llm_svc)
            if not eval_agent:
                return ServiceResult.fail("ATS evaluator agent not found")

            eval_result = await eval_agent.execute(
                user_id=user_id,
                job_description=job.description_md or job.description_raw or "",
                resume_content=version.content_markdown or "",
            )
            if not eval_result.success:
                version.status = "failed"
                return ServiceResult.fail(f"ATS evaluation failed: {eval_result.error}")

            eval_data = eval_result.data or {}
            ats_score = float(eval_data.get("ats_score", 0))
            version.ats_score = ats_score
            version.status = "ats_evaluated"

            from app.domains.ats.models import ATSEvaluation

            evaluation = ATSEvaluation(
                user_id=user_id,
                job_id=job_id,
                resume_version_id=version.id,
                iteration_number=iteration,
                ats_score=ats_score,
                keyword_match_score=eval_data.get("keyword_match_score"),
                format_score=eval_data.get("format_score"),
                relevance_score=eval_data.get("relevance_score"),
                strengths=eval_data.get("strengths"),
                weaknesses=eval_data.get("weaknesses"),
                recommendations=eval_data.get("recommendations"),
                passed_threshold=ats_score >= target_score,
                threshold_score=target_score,
            )
            await self._uow.ats_evaluations.create(evaluation)

            from app.domains.ats.models import ATSIteration

            ai_iteration = ATSIteration(
                ats_evaluation_id=evaluation.id,
                iteration_number=iteration,
                score_delta=ats_score - previous_score,
            )
            await self._uow.ats_iterations.create(ai_iteration)

            if best_version is None or ats_score > best_score:
                best_version = version
                best_score = ats_score
                ats_optimization_run.final_score = ats_score
                ats_optimization_run.final_resume_version_id = version.id

            if ats_score >= target_score:
                version.is_approved = True
                version.approved_by = user_id
                version.approved_at = datetime.now(timezone.utc)
                version.status = "approved"
                ats_optimization_run.status = "completed"
                break

            previous_score = int(ats_score)
            tailoring_notes = (
                eval_data.get("recommendations") or []
            )
            if isinstance(tailoring_notes, list):
                tailoring_notes = "; ".join(
                    r.get("text", str(r)) if isinstance(r, dict) else str(r)
                    for r in tailoring_notes
                )

        ats_optimization_run.iterations_completed = iterations_completed
        ats_optimization_run.completed_at = datetime.now(timezone.utc)
        if iterations_completed >= max_iterations and best_score < target_score:
            ats_optimization_run.status = "max_iterations_reached"

        if not best_version:
            return ServiceResult.fail("No version was produced")

        events = [
            DomainEvent(
                aggregate_id=str(best_version.id),
                event_type="ResumeVersionCreated",
                payload={
                    "master_resume_id": str(master_resume_id),
                    "job_id": str(job_id),
                    "version_number": best_version.version_number,
                    "ats_score": best_score,
                    "passed_threshold": best_score >= target_score,
                    "optimization_run_id": str(ats_optimization_run.id),
                },
            ),
        ]
        return ServiceResult.ok(best_version, events=events)

    async def run_tailor_and_evaluate(
        self, user_id: uuid.UUID, master_resume_id: uuid.UUID, job_id: uuid.UUID
    ) -> ServiceResult:
        return await self.process_tailor(
            user_id=user_id,
            master_resume_id=master_resume_id,
            job_id=job_id,
        )
