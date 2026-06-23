"""Create ATS core tables: ats_evaluations, ats_optimization_runs

Revision ID: 0005
Revises: 0004
Create Date: 2026-06-09

Migration Type: schema
Risk Level: high
Estimated Duration: 5 minutes
Tables Affected: ats_evaluations, ats_optimization_runs
Requires Application Change: true
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0005'
down_revision: Union[str, None] = '0004'
branch_labels = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('ats_evaluations',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('job_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('jobs.id'), nullable=False),
        sa.Column('resume_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_versions.id'), nullable=False),
        sa.Column('iteration_number', sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column('ats_score', sa.Numeric(5, 2), nullable=False),
        sa.Column('keyword_match_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('format_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('relevance_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('matched_keywords', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('missing_keywords', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('strengths', postgresql.JSONB(), nullable=True),
        sa.Column('weaknesses', postgresql.JSONB(), nullable=True),
        sa.Column('recommendations', postgresql.JSONB(), nullable=True),
        sa.Column('raw_llm_response', sa.Text(), nullable=True),
        sa.Column('model_used', sa.String(255), nullable=True),
        sa.Column('passed_threshold', sa.Boolean(), nullable=True),
        sa.Column('threshold_score', sa.Integer(), server_default=sa.text("85"), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("ats_score BETWEEN 0 AND 100", name='valid_ats_score'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table('ats_optimization_runs',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('job_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('jobs.id'), nullable=False),
        sa.Column('master_resume_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('master_resumes.id'), nullable=False),
        sa.Column('status', sa.String(50), server_default=sa.text("'running'"), nullable=False),
        sa.Column('iterations_completed', sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column('max_iterations', sa.Integer(), server_default=sa.text("3"), nullable=False),
        sa.Column('target_score', sa.Integer(), server_default=sa.text("85"), nullable=False),
        sa.Column('final_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('final_resume_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_versions.id', ondelete='SET NULL'), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("status IN ('running', 'completed', 'failed', 'max_iterations_reached')", name='valid_optimization_run_status'),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_index('idx_ats_eval_user', 'ats_evaluations', ['user_id'])
    op.create_index('idx_ats_eval_job', 'ats_evaluations', ['job_id'])
    op.create_index('idx_ats_eval_version', 'ats_evaluations', ['resume_version_id'])
    op.create_index('idx_ats_eval_score', 'ats_evaluations', ['ats_score'])
    op.create_index('idx_ats_opt_user', 'ats_optimization_runs', ['user_id'])
    op.create_index('idx_ats_opt_job', 'ats_optimization_runs', ['job_id'])
    op.create_index('idx_ats_opt_status', 'ats_optimization_runs', ['status'])


def downgrade() -> None:
    op.drop_table('ats_optimization_runs')
    op.drop_table('ats_evaluations')
