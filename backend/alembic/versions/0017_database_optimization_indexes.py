"""
Database optimization: Add missing indexes, GIN indexes for JSONB,
composite indexes for common queries, and foreign key indexes.

Created: 2026-06-23
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # GIN indexes for JSONB columns (improves JSONB query performance)
    # ------------------------------------------------------------------
    op.create_index(
        "idx_agent_runs_input_payload_gin",
        "agent_runs",
        [sa.text("input_payload gin")],
        postgresql_using="gin",
    )
    op.create_index(
        "idx_agent_runs_output_payload_gin",
        "agent_runs",
        [sa.text("output_payload gin")],
        postgresql_using="gin",
    )
    op.create_index(
        "idx_llm_responses_response_json_gin",
        "llm_responses",
        [sa.text("response_json gin")],
        postgresql_using="gin",
    )
    op.create_index(
        "idx_execution_logs_input_data_gin",
        "execution_logs",
        [sa.text("input_data gin")],
        postgresql_using="gin",
    )
    op.create_index(
        "idx_execution_logs_output_data_gin",
        "execution_logs",
        [sa.text("output_data gin")],
        postgresql_using="gin",
    )
    op.create_index(
        "idx_jobs_description_gin",
        "jobs",
        [sa.text("description gin")],
        postgresql_using="gin",
    )
    op.create_index(
        "idx_company_research_data_gin",
        "company_research",
        [sa.text("research_data gin")],
        postgresql_using="gin",
    )

    # ------------------------------------------------------------------
    # Composite indexes for common query patterns
    # ------------------------------------------------------------------
    op.create_index(
        "idx_agent_runs_user_status",
        "agent_runs",
        ["user_id", "status"],
        postgresql_where=sa.text("user_id IS NOT NULL"),
    )
    op.create_index(
        "idx_agent_runs_agent_status",
        "agent_runs",
        ["agent_name", "status"],
    )
    op.create_index(
        "idx_agent_runs_created_at",
        "agent_runs",
        ["created_at"],
    )
    op.create_index(
        "idx_llm_responses_run_model",
        "llm_responses",
        ["agent_run_id", "model_name"],
    )
    op.create_index(
        "idx_llm_responses_provider",
        "llm_responses",
        ["model_provider", "created_at"],
    )
    op.create_index(
        "idx_execution_logs_run_step",
        "execution_logs",
        ["agent_run_id", "step_number"],
    )
    op.create_index(
        "idx_execution_logs_status",
        "execution_logs",
        ["status", "created_at"],
    )

    op.create_index(
        "idx_jobs_company_source",
        "jobs",
        ["company_id", "source_id"],
    )
    op.create_index(
        "idx_jobs_posted_date",
        "jobs",
        ["posted_at"],
    )
    op.create_index(
        "idx_jobs_title_company",
        "jobs",
        ["title", "company_id"],
    )

    op.create_index(
        "idx_applications_user_status",
        "applications",
        ["user_id", "status"],
    )
    op.create_index(
        "idx_applications_job_user",
        "applications",
        ["job_id", "user_id"],
    )
    op.create_index(
        "idx_applications_created_at",
        "applications",
        ["created_at"],
    )
    op.create_index(
        "idx_application_events_app",
        "application_events",
        ["application_id", "created_at"],
    )
    op.create_index(
        "idx_application_status_history_app",
        "application_status_history",
        ["application_id", "changed_at"],
    )

    op.create_index(
        "idx_ats_evaluations_job",
        "ats_evaluations",
        ["job_id", "created_at"],
    )
    op.create_index(
        "idx_ats_evaluations_resume_score",
        "ats_evaluations",
        ["resume_version_id", "ats_score"],
    )
    op.create_index(
        "idx_keyword_analysis_eval",
        "keyword_analysis",
        ["evaluation_id"],
    )
    op.create_index(
        "idx_improvement_suggestions_eval",
        "improvement_suggestions",
        ["evaluation_id"],
    )

    op.create_index(
        "idx_resume_versions_master",
        "resume_versions",
        ["master_resume_id", "version_number"],
    )
    op.create_index(
        "idx_resume_sections_version",
        "resume_sections",
        ["resume_version_id", "section_type"],
    )
    op.create_index(
        "idx_resume_embeddings_version",
        "resume_embeddings",
        ["resume_version_id"],
    )
    op.create_index(
        "idx_resume_version_history_version",
        "resume_version_history",
        ["resume_version_id", "created_at"],
    )

    op.create_index(
        "idx_interviews_user_scheduled",
        "interviews",
        ["user_id", "scheduled_at"],
    )
    op.create_index(
        "idx_interviews_company",
        "interviews",
        ["company_id"],
    )
    op.create_index(
        "idx_interview_rounds_interview",
        "interview_rounds",
        ["interview_id", "round_number"],
    )

    op.create_index(
        "idx_job_matches_job_score",
        "job_matches",
        ["job_id", "match_score"],
    )
    op.create_index(
        "idx_saved_jobs_user",
        "saved_jobs",
        ["user_id", "created_at"],
    )

    op.create_index(
        "idx_cover_letters_user_job",
        "cover_letters",
        ["user_id", "job_id"],
    )
    op.create_index(
        "idx_cover_letters_created",
        "cover_letters",
        ["created_at"],
    )

    op.create_index(
        "idx_application_metrics_user_period",
        "application_metrics",
        ["user_id", "period_start"],
    )
    op.create_index(
        "idx_resume_metrics_user_period",
        "resume_metrics",
        ["user_id", "period_start"],
    )
    op.create_index(
        "idx_ats_metrics_user_period",
        "ats_metrics",
        ["user_id", "period_start"],
    )
    op.create_index(
        "idx_interview_metrics_user_period",
        "interview_metrics",
        ["user_id", "period_start"],
    )
    op.create_index(
        "idx_agent_metrics_user_period",
        "agent_metrics",
        ["user_id", "period_start"],
    )

    op.create_index(
        "idx_audit_logs_table_record",
        "audit_logs",
        ["table_name", "record_id", "created_at"],
    )
    op.create_index(
        "idx_audit_logs_user",
        "audit_logs",
        ["user_id", "created_at"],
    )
    op.create_index(
        "idx_audit_logs_operation",
        "audit_logs",
        ["operation", "created_at"],
    )

    op.create_index(
        "idx_users_last_login",
        "users",
        ["last_login_at"],
    )
    op.create_index(
        "idx_users_email",
        "users",
        [sa.text("lower(email)")],
        postgresql_using="btree",
    )

    op.create_index(
        "idx_companies_name",
        "companies",
        [sa.text("lower(name)")],
        postgresql_using="btree",
    )
    op.create_index(
        "idx_job_sources_name",
        "job_sources",
        ["name"],
    )

    op.create_index(
        "idx_prompt_templates_category",
        "prompt_templates",
        ["category", "is_active"],
    )
    op.create_index(
        "idx_evaluation_results_agent_run",
        "evaluation_results",
        ["agent_run_id", "evaluation_type"],
    )
    op.create_index(
        "idx_evaluation_results_type_score",
        "evaluation_results",
        ["evaluation_type", "score"],
    )

    op.create_index(
        "idx_market_intelligence_user",
        "market_intelligence",
        ["user_id", "created_at"],
    )
    op.create_index(
        "idx_interview_preparation_user",
        "interview_preparation",
        ["user_id", "created_at"],
    )
    op.create_index(
        "idx_user_skills_user",
        "user_skills",
        ["user_id", "skill_name"],
    )
    op.create_index(
        "idx_user_blacklisted_companies_user",
        "user_blacklisted_companies",
        ["user_id"],
    )

    op.create_index(
        "idx_resume_files_user",
        "resume_files",
        ["user_id", "created_at"],
    )

    op.create_index(
        "idx_application_documents_app",
        "application_documents",
        ["application_id"],
    )


def downgrade() -> None:
    op.drop_index("idx_agent_runs_input_payload_gin", if_exists=True)
    op.drop_index("idx_agent_runs_output_payload_gin", if_exists=True)
    op.drop_index("idx_llm_responses_response_json_gin", if_exists=True)
    op.drop_index("idx_execution_logs_input_data_gin", if_exists=True)
    op.drop_index("idx_execution_logs_output_data_gin", if_exists=True)
    op.drop_index("idx_jobs_description_gin", if_exists=True)
    op.drop_index("idx_company_research_data_gin", if_exists=True)
    op.drop_index("idx_agent_runs_user_status", if_exists=True)
    op.drop_index("idx_agent_runs_agent_status", if_exists=True)
    op.drop_index("idx_agent_runs_created_at", if_exists=True)
    op.drop_index("idx_llm_responses_run_model", if_exists=True)
    op.drop_index("idx_llm_responses_provider", if_exists=True)
    op.drop_index("idx_execution_logs_run_step", if_exists=True)
    op.drop_index("idx_execution_logs_status", if_exists=True)
    op.drop_index("idx_jobs_company_source", if_exists=True)
    op.drop_index("idx_jobs_posted_date", if_exists=True)
    op.drop_index("idx_jobs_title_company", if_exists=True)
    op.drop_index("idx_applications_user_status", if_exists=True)
    op.drop_index("idx_applications_job_user", if_exists=True)
    op.drop_index("idx_applications_created_at", if_exists=True)
    op.drop_index("idx_application_events_app", if_exists=True)
    op.drop_index("idx_application_status_history_app", if_exists=True)
    op.drop_index("idx_ats_evaluations_job", if_exists=True)
    op.drop_index("idx_ats_evaluations_resume_score", if_exists=True)
    op.drop_index("idx_keyword_analysis_eval", if_exists=True)
    op.drop_index("idx_improvement_suggestions_eval", if_exists=True)
    op.drop_index("idx_resume_versions_master", if_exists=True)
    op.drop_index("idx_resume_sections_version", if_exists=True)
    op.drop_index("idx_resume_embeddings_version", if_exists=True)
    op.drop_index("idx_resume_version_history_version", if_exists=True)
    op.drop_index("idx_interviews_user_scheduled", if_exists=True)
    op.drop_index("idx_interviews_company", if_exists=True)
    op.drop_index("idx_interview_rounds_interview", if_exists=True)
    op.drop_index("idx_job_matches_job_score", if_exists=True)
    op.drop_index("idx_saved_jobs_user", if_exists=True)
    op.drop_index("idx_cover_letters_user_job", if_exists=True)
    op.drop_index("idx_cover_letters_created", if_exists=True)
    op.drop_index("idx_application_metrics_user_period", if_exists=True)
    op.drop_index("idx_resume_metrics_user_period", if_exists=True)
    op.drop_index("idx_ats_metrics_user_period", if_exists=True)
    op.drop_index("idx_interview_metrics_user_period", if_exists=True)
    op.drop_index("idx_agent_metrics_user_period", if_exists=True)
    op.drop_index("idx_audit_logs_table_record", if_exists=True)
    op.drop_index("idx_audit_logs_user", if_exists=True)
    op.drop_index("idx_audit_logs_operation", if_exists=True)
    op.drop_index("idx_users_last_login", if_exists=True)
    op.drop_index("idx_users_email", if_exists=True)
    op.drop_index("idx_companies_name", if_exists=True)
    op.drop_index("idx_job_sources_name", if_exists=True)
    op.drop_index("idx_prompt_templates_category", if_exists=True)
    op.drop_index("idx_evaluation_results_agent_run", if_exists=True)
    op.drop_index("idx_evaluation_results_type_score", if_exists=True)
    op.drop_index("idx_market_intelligence_user", if_exists=True)
    op.drop_index("idx_interview_preparation_user", if_exists=True)
    op.drop_index("idx_user_skills_user", if_exists=True)
    op.drop_index("idx_user_blacklisted_companies_user", if_exists=True)
    op.drop_index("idx_resume_files_user", if_exists=True)
    op.drop_index("idx_application_documents_app", if_exists=True)
