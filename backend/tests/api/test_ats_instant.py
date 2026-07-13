import uuid
import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.base.service import ServiceResult
from app.ai.hiring_agent.models import HiringAgentEvaluation, ScoreBreakdown, CategoryScore, BonusPoints, Deductions
from app.main import create_app
from app.core.auth import get_current_user


@pytest.mark.asyncio
async def test_evaluate_instant_and_finalize_mock_flow():
    # 1. Setup FastAPI application with mocked auth
    app = create_app()
    
    mock_user = MagicMock()
    mock_user.id = uuid.uuid4()
    mock_user.email = "mock_user@example.com"
    
    app.dependency_overrides[get_current_user] = lambda: mock_user

    # 2. Mock UOW and database records
    mock_uow = MagicMock()
    
    import datetime
    mock_job = MagicMock()
    mock_job.id = uuid.uuid4()
    mock_job.user_id = mock_user.id
    mock_job.external_id = None
    mock_job.source = "mock"
    mock_job.source_url = "http://mock"
    mock_job.company_name = "Draft Company"
    mock_job.company_website = None
    mock_job.company_logo_url = None
    mock_job.company_size = None
    mock_job.company_industry = None
    mock_job.role_title = "Draft Position"
    mock_job.role_level = None
    mock_job.department = None
    mock_job.location = None
    mock_job.work_mode = None
    mock_job.employment_type = None
    mock_job.salary_min = None
    mock_job.salary_max = None
    mock_job.salary_currency = "USD"
    mock_job.description_md = None
    mock_job.tech_stack = []
    mock_job.posted_at = None
    mock_job.expires_at = None
    mock_job.status = "draft"
    mock_job.created_at = datetime.datetime.now(datetime.timezone.utc)
    mock_job.updated_at = datetime.datetime.now(datetime.timezone.utc)
    
    mock_eval = MagicMock()
    mock_eval.id = uuid.uuid4()
    mock_eval.job_id = mock_job.id

    mock_uow.jobs.get_by_id = AsyncMock(return_value=mock_job)
    mock_uow.jobs.get_with_details = AsyncMock(return_value=mock_job)
    mock_uow.jobs.create = AsyncMock()
    mock_company = MagicMock()
    mock_company.name = "Google"
    mock_uow.companies.find_or_create = AsyncMock(return_value=mock_company)
    mock_uow.commit = AsyncMock()
    
    # Mock the SQLAlchemy query in evaluate_instant that fetches the newly created ATSEvaluation
    mock_scalar = MagicMock()
    mock_scalar.scalar_one_or_none = MagicMock(return_value=mock_eval)
    mock_uow.session.execute = AsyncMock(return_value=mock_scalar)

    # 3. Create dummy evaluation structures
    dummy_eval = HiringAgentEvaluation(
        scores=ScoreBreakdown(
            open_source=CategoryScore(score=15, max=25, evidence="Good GitHub stars"),
            self_projects=CategoryScore(score=20, max=25, evidence="Strong projects"),
            production=CategoryScore(score=10, max=25, evidence="Prod experience"),
            technical_skills=CategoryScore(score=22, max=25, evidence="FastAPI match"),
        ),
        bonus_points=BonusPoints(items=[], total=0),
        deductions=Deductions(items=[], total=0),
        total_score=67,
        hire_recommendation="maybe",
        summary="Nice draft",
        top_strengths=["FastAPI"],
        key_gaps=["Production scale"],
        ats_score=67,
        keyword_match_score=70,
        format_score=80,
    )

    # 4. Run test request against the client
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Patch UOW helper and hiring agent service methods
        with patch("app.domains.ats.router._get_uow", return_value=mock_uow), \
             patch("app.domains.jobs.router._get_uow", return_value=mock_uow), \
             patch("app.services.ats.hiring_agent_service.HiringAgentService.evaluate", return_value=ServiceResult.ok(dummy_eval)), \
             patch("app.services.ats.hiring_agent_service.HiringAgentService.get_report", return_value=ServiceResult.ok({
                 "evaluation_id": str(mock_eval.id),
                 "job_id": str(mock_job.id),
                 "ats_score": 67.0,
                 "passed_threshold": False,
                 "github_enriched": False,
                 **dummy_eval.to_db_dict()
             })):

            # Call instant evaluate endpoint
            response = await client.post(
                "/api/v1/ats/evaluate-instant",
                json={
                    "resume_version_id": str(uuid.uuid4()),
                    "job_description": "We need a Senior Developer with FastAPI skills.",
                }
            )
            assert response.status_code == 201
            data = response.json()
            assert data["job_id"] == str(mock_job.id)
            assert data["ats_score"] == 67
            
            # Call finalize draft job endpoint
            finalize_resp = await client.post(
                f"/api/v1/jobs/{mock_job.id}/finalize-draft",
                json={
                    "company_name": "Google",
                    "role_title": "Senior Staff Developer",
                }
            )
            assert finalize_resp.status_code == 200
            
            # Verify fields on mock job were updated
            assert mock_job.company_name == "Google"
            assert mock_job.role_title == "Senior Staff Developer"
            assert mock_job.status == "active"
            assert mock_uow.commit.called
