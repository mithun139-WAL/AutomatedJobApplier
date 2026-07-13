"""
app/services/ats/hiring_agent_service.py

Orchestrates the full hiring-agent pipeline:
1. Load resume content + job description from DB
2. Optionally enrich with GitHub profile data
3. Call HiringAgentEvaluatorAgent via the standard AI pipeline (Groq/NIM)
4. Parse and persist enhanced scores to ATSEvaluation.hiring_agent_scores
5. Return a rich HiringAgentEvaluation result

Based on interviewstreet/hiring-agent, adapted to use the existing
AutomatedJobApplier AI provider infrastructure (no Ollama dependency).
"""

from __future__ import annotations

import logging
import uuid

from app.ai.agents.registry import AgentRegistry
from app.ai.hiring_agent.github_enricher import GitHubEnricher
from app.ai.hiring_agent.models import GitHubProfile, HiringAgentEvaluation
from app.domains.ats.models import ATSEvaluation
from app.services.ai import AgentService, LLMService
from app.services.base.service import AbstractService, ServiceResult
from app.config import settings

logger = logging.getLogger("app.services.ats.hiring_agent_service")


class HiringAgentService(AbstractService):
    """
    Runs the full hiring-agent evaluation pipeline and persists results.

    Usage:
        service = HiringAgentService(uow)
        result = await service.evaluate(
            user_id=...,
            job_id=...,
            resume_version_id=...,
            github_username="someuser",   # optional
        )
        if result.success:
            report = result.data  # HiringAgentEvaluation
    """

    async def evaluate(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        resume_version_id: uuid.UUID,
        github_username: str | None = None,
        model_override: str | None = None,
    ) -> ServiceResult[HiringAgentEvaluation]:
        """
        Run the complete hiring-agent evaluation for a resume vs. a job.

        Steps:
          1. Load resume content and job description from DB
          2. Optionally fetch GitHub profile if username provided
          3. Invoke HiringAgentEvaluatorAgent
          4. Persist results to ATSEvaluation
          5. Return HiringAgentEvaluation

        Args:
            user_id: ID of the user requesting the evaluation
            job_id: ID of the job to evaluate against
            resume_version_id: ID of the resume version to evaluate
            github_username: Optional GitHub username for enrichment
            model_override: Optional model name override

        Returns:
            ServiceResult containing HiringAgentEvaluation on success
        """
        # ----------------------------------------------------------------
        # Step 1: Load data
        # ----------------------------------------------------------------
        resume_version = await self._uow.resume_versions.get_with_content(resume_version_id)
        if not resume_version:
            return ServiceResult.fail("Resume version not found")

        job = await self._uow.jobs.get_by_id(job_id)
        if not job:
            return ServiceResult.fail("Job not found")

        resume_content = resume_version.content_markdown or ""
        if not resume_content.strip():
            return ServiceResult.fail(
                "Resume has no markdown content. Please ensure the resume has been processed."
            )

        job_description = job.description_md or job.description_raw or ""
        if not job_description.strip():
            return ServiceResult.fail("Job has no description available.")

        # ----------------------------------------------------------------
        # Step 2: Optional GitHub enrichment
        # ----------------------------------------------------------------
        github_profile: GitHubProfile | None = None
        enrichment_enabled = (
            settings.HIRING_AGENT_GITHUB_ENRICHMENT
            and bool(github_username or settings.GITHUB_TOKEN)
        )

        if enrichment_enabled and github_username:
            logger.info("Fetching GitHub profile for username: %s", github_username)
            enricher = GitHubEnricher()
            try:
                github_profile = await enricher.enrich(github_username)
                if github_profile:
                    logger.info(
                        "GitHub enrichment complete: %d repos, followers=%d",
                        github_profile.public_repos,
                        github_profile.followers,
                    )
                else:
                    logger.warning("GitHub user not found or rate limited: %s", github_username)
            except Exception as e:
                logger.error("GitHub enrichment failed: %s", e)
                github_profile = None

        github_section = github_profile.to_context_string() if github_profile else ""

        # ----------------------------------------------------------------
        # Step 3: Run the agent
        # ----------------------------------------------------------------
        agent_svc = AgentService(self._uow)
        llm_svc = LLMService(self._uow)
        agent = AgentRegistry.get("hiring_agent_evaluator", agent_svc, llm_svc)
        if not agent:
            return ServiceResult.fail("HiringAgentEvaluatorAgent not registered")

        # Use the hiring-agent specific model if configured
        effective_model = (
            model_override
            or (settings.HIRING_AGENT_MODEL if settings.HIRING_AGENT_MODEL else None)
        )

        logger.info(
            "Running hiring-agent evaluation for resume=%s job=%s model=%s",
            resume_version_id,
            job_id,
            effective_model or "default",
        )

        ai_result = await agent.execute(
            user_id=user_id,
            job_description=job_description,
            resume_content=resume_content,
            github_section=github_section,
            model_override=effective_model,
        )

        if not ai_result.success:
            error_msg = ai_result.error or "Hiring-agent evaluation failed"
            logger.error("Agent execution failed: %s", error_msg)
            return ServiceResult.fail(error_msg)

        # ----------------------------------------------------------------
        # Step 4: Parse the LLM response
        # ----------------------------------------------------------------
        raw_data = ai_result.data or {}
        try:
            evaluation_result = HiringAgentEvaluation.from_llm_dict(raw_data)
        except Exception as e:
            logger.error("Failed to parse hiring-agent response: %s\nRaw: %s", e, raw_data)
            return ServiceResult.fail(f"Failed to parse evaluation response: {e}")

        # ----------------------------------------------------------------
        # Step 5: Persist to ATSEvaluation
        # ----------------------------------------------------------------
        threshold_score = settings.ATS_TARGET_SCORE
        ats_score_val = float(evaluation_result.ats_score)
        passed = ats_score_val >= threshold_score

        evaluation = ATSEvaluation(
            user_id=user_id,
            job_id=job_id,
            resume_version_id=resume_version_id,
            iteration_number=1,
            # Standard ATS scores (from the enhanced prompt)
            ats_score=ats_score_val,
            keyword_match_score=float(evaluation_result.keyword_match_score),
            format_score=float(evaluation_result.format_score),
            relevance_score=float(evaluation_result.total_score),  # Use total as relevance
            matched_keywords=[],
            missing_keywords=evaluation_result.key_gaps[:20],  # Top gaps as missing keywords
            strengths={"items": evaluation_result.top_strengths},
            weaknesses={"items": evaluation_result.key_gaps},
            recommendations={"summary": evaluation_result.summary},
            raw_llm_response=ai_result.text,
            model_used=ai_result.model,
            passed_threshold=passed,
            threshold_score=threshold_score,
            # Hiring-agent enhanced fields
            hiring_agent_scores=evaluation_result.to_db_dict(),
            github_username=github_username,
            github_enriched=github_profile is not None,
        )
        await self._uow.ats_evaluations.create(evaluation)

        # Update the resume version's ATS score
        await self._uow.resume_versions.update_ats_score(
            resume_version_id, ats_score_val
        )

        logger.info(
            "Hiring-agent evaluation complete: total_score=%d hire_recommendation=%s",
            evaluation_result.total_score,
            evaluation_result.hire_recommendation,
        )

        return ServiceResult.ok(evaluation_result)

    async def get_report(
        self, evaluation_id: uuid.UUID
    ) -> ServiceResult[dict]:
        """
        Retrieve a previously stored hiring-agent evaluation report.

        Returns the full structured report including category scores,
        bonus/deductions, GitHub enrichment status, and hire recommendation.
        """
        evaluation = await self._uow.ats_evaluations.get_by_id(evaluation_id)
        if not evaluation:
            return ServiceResult.fail("Evaluation not found")

        if not evaluation.hiring_agent_scores:
            return ServiceResult.fail(
                "This evaluation does not have hiring-agent scores. "
                "Use POST /ats/evaluate-enhanced to run the enhanced evaluation."
            )

        report = {
            "evaluation_id": str(evaluation.id),
            "job_id": str(evaluation.job_id),
            "resume_version_id": str(evaluation.resume_version_id),
            "ats_score": float(evaluation.ats_score),
            "passed_threshold": evaluation.passed_threshold,
            "github_enriched": evaluation.github_enriched,
            "github_username": evaluation.github_username,
            "model_used": evaluation.model_used,
            "created_at": evaluation.created_at.isoformat() if evaluation.created_at else None,
            **evaluation.hiring_agent_scores,  # Inline the full hiring-agent data
        }

        return ServiceResult.ok(report)
