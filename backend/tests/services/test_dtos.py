from __future__ import annotations

import uuid

from pydantic import ValidationError
import pytest

from app.schemas.ai.responses import (
    AnalyticsResponse,
    CompanyResearchResponse,
    CoverLetterResponse,
    ExecutionMetadata,
    InterviewPrepResponse,
    JobMatchComponent,
    JobMatchResponse,
    ResumeEvaluationResponse,
    ResumeTailorResponse,
)


class TestExecutionMetadata:
    def test_minimal_metadata(self):
        meta = ExecutionMetadata(
            provider="groq",
            model="llama-3.1-70b",
            latency_ms=100,
            tokens_input=50,
            tokens_output=30,
        )
        assert meta.provider == "groq"
        assert meta.model == "llama-3.1-70b"
        assert meta.latency_ms == 100

    def test_metadata_with_all_fields(self):
        meta = ExecutionMetadata(
            provider="groq",
            model="llama-3.1-70b",
            latency_ms=100,
            tokens_input=50,
            tokens_output=30,
            agent_run_id="run-123",
            finish_reason="stop",
        )
        assert meta.agent_run_id == "run-123"
        assert meta.finish_reason == "stop"


class TestResumeEvaluationResponse:
    def test_valid_response(self):
        uid = uuid.uuid4()
        data = ResumeEvaluationResponse(
            evaluation_id=uid,
            ats_score=85.0,
            keyword_match_score=80.0,
            format_score=90.0,
            relevance_score=82.0,
            strengths=["Clear formatting"],
            weaknesses=["Missing keywords"],
            recommendations=[{"category": "keywords", "text": "Add keywords", "priority": "high"}],
            passed_threshold=True,
            execution=ExecutionMetadata(
                provider="groq", model="llama", latency_ms=100, tokens_input=50, tokens_output=30
            ),
        )
        assert data.evaluation_id == uid
        assert data.ats_score == 85.0
        assert data.passed_threshold is True

    def test_required_fields(self):
        with pytest.raises(ValidationError):
            ResumeEvaluationResponse(
                evaluation_id="not-a-uuid",
                ats_score="invalid",
                keyword_match_score=80.0,
                format_score=90.0,
                relevance_score=82.0,
                passed_threshold=True,
                execution="not-an-object",
            )


class TestResumeTailorResponse:
    def test_valid_response(self):
        data = ResumeTailorResponse(
            version_id=uuid.uuid4(),
            master_resume_id=uuid.uuid4(),
            job_id=uuid.uuid4(),
            content_markdown="Tailored resume",
            tailoring_notes="Optimized",
            changes_made=[{"section": "exp", "change_type": "rephrased", "description": "Improved"}],
            execution=ExecutionMetadata(
                provider="groq", model="llama", latency_ms=100, tokens_input=50, tokens_output=30
            ),
        )
        assert data.content_markdown == "Tailored resume"
        assert len(data.changes_made) == 1


class TestJobMatchResponse:
    def test_valid_response(self):
        data = JobMatchResponse(
            match_id=uuid.uuid4(),
            job_id=uuid.uuid4(),
            match_score=78.0,
            matched_skills=["Python"],
            missing_skills=["Go"],
            reasoning="Good fit",
            score_breakdown=[
                JobMatchComponent(name="skills", score=80.0),
                JobMatchComponent(name="experience", score=75.0),
            ],
            execution=ExecutionMetadata(
                provider="groq", model="llama", latency_ms=100, tokens_input=50, tokens_output=30
            ),
        )
        assert data.match_score == 78.0
        assert len(data.score_breakdown) == 2

    def test_job_match_component(self):
        comp = JobMatchComponent(name="skills", score=85.0)
        assert comp.name == "skills"
        assert comp.score == 85.0


class TestCoverLetterResponse:
    def test_valid_response(self):
        data = CoverLetterResponse(
            cover_letter_id=uuid.uuid4(),
            job_id=uuid.uuid4(),
            title="Cover Letter",
            content="Dear Hiring Manager...",
            version_number=1,
            execution=ExecutionMetadata(
                provider="groq", model="llama", latency_ms=100, tokens_input=50, tokens_output=30
            ),
        )
        assert data.title == "Cover Letter"
        assert data.version_number == 1


class TestInterviewPrepResponse:
    def test_valid_response(self):
        data = InterviewPrepResponse(
            likely_questions=["Tell me about yourself"],
            preparation_tips="Be concise",
            topics_to_review=["Python"],
            suggested_stories=[{"title": "Project X"}],
            execution=ExecutionMetadata(
                provider="groq", model="llama", latency_ms=100, tokens_input=50, tokens_output=30
            ),
        )
        assert len(data.likely_questions) == 1


class TestCompanyResearchResponse:
    def test_valid_response(self):
        data = CompanyResearchResponse(
            company_name="Test Corp",
            company_profile="A tech company",
            tech_stack=["Python", "AWS"],
            culture_notes="Remote-first",
            recent_news="Series B",
            interview_tips="Focus on backend",
            preparation_questions=["Why us?"],
            execution=ExecutionMetadata(
                provider="groq", model="llama", latency_ms=100, tokens_input=50, tokens_output=30
            ),
        )
        assert data.company_name == "Test Corp"
        assert len(data.tech_stack) == 2


class TestAnalyticsResponse:
    def test_valid_response(self):
        data = AnalyticsResponse(
            summary="Good progress",
            key_insights=[{"insight": "Score improving", "impact": "high", "confidence": 0.9}],
            recommendations=[{"action": "Apply more", "priority": "high", "expected_impact": "More interviews"}],
            areas_of_improvement=["Interview skills"],
            execution=ExecutionMetadata(
                provider="groq", model="llama", latency_ms=100, tokens_input=50, tokens_output=30
            ),
        )
        assert data.summary == "Good progress"
        assert len(data.key_insights) == 1
