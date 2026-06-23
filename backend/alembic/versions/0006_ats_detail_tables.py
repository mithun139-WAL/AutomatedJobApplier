"""Create ATS detail tables: ats_iterations, keyword_analysis, improvement_suggestions

Revision ID: 0006
Revises: 0005
Create Date: 2026-06-09

Migration Type: schema
Risk Level: high
Estimated Duration: 5 minutes
Tables Affected: ats_iterations, keyword_analysis, improvement_suggestions
Requires Application Change: true
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0006'
down_revision: Union[str, None] = '0005'
branch_labels = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('ats_iterations',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('evaluation_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('ats_evaluations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('resume_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_versions.id'), nullable=False),
        sa.Column('iteration_number', sa.Integer(), nullable=False),
        sa.Column('previous_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('score_delta', sa.Numeric(5, 2), nullable=True),
        sa.Column('sections_changed', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('skills_added', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('skills_removed', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('tailoring_strategy', sa.Text(), nullable=True),
        sa.Column('agent_run_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint('evaluation_id', 'iteration_number', name='uq_iteration_number'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table('keyword_analysis',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('iteration_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('ats_iterations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('keyword', sa.String(255), nullable=False),
        sa.Column('category', sa.String(100), nullable=True),
        sa.Column('importance', sa.String(50), nullable=True),
        sa.Column('is_matched', sa.Boolean(), nullable=False),
        sa.Column('match_type', sa.String(50), nullable=True),
        sa.Column('context_before', sa.Text(), nullable=True),
        sa.Column('context_after', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("importance IN ('required', 'preferred', 'optional')", name='ck_keyword_importance'),
        sa.CheckConstraint("match_type IN ('exact', 'synonym', 'partial', 'missing')", name='ck_keyword_match'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table('improvement_suggestions',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('iteration_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('ats_iterations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('category', sa.String(50), nullable=False),
        sa.Column('priority', sa.String(20), server_default=sa.text("'medium'"), nullable=False),
        sa.Column('suggestion_text', sa.Text(), nullable=False),
        sa.Column('target_section', sa.String(50), nullable=True),
        sa.Column('target_keyword', sa.String(255), nullable=True),
        sa.Column('expected_impact', sa.String(50), nullable=True),
        sa.Column('was_applied', sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column('applied_in_iteration', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("category IN ('keyword', 'format', 'experience', 'skills', 'education', 'relevance')", name='ck_suggestion_category'),
        sa.CheckConstraint("priority IN ('critical', 'high', 'medium', 'low')", name='ck_suggestion_priority'),
        sa.CheckConstraint("expected_impact IN ('high', 'medium', 'low')", name='ck_suggestion_impact'),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_index('idx_iterations_eval', 'ats_iterations', ['evaluation_id'])
    op.create_index('idx_iterations_version', 'ats_iterations', ['resume_version_id'])
    op.execute(sa.text("CREATE INDEX idx_iterations_delta ON ats_iterations (score_delta) WHERE score_delta IS NOT NULL"))

    op.create_index('idx_keyword_iteration', 'keyword_analysis', ['iteration_id'])
    op.create_index('idx_keyword_name', 'keyword_analysis', ['keyword'])
    op.create_index('idx_keyword_matched', 'keyword_analysis', ['iteration_id', 'is_matched'])
    op.create_index('idx_keyword_analysis_lookup', 'keyword_analysis', ['keyword', 'is_matched', 'category'])

    op.create_index('idx_suggestions_iteration', 'improvement_suggestions', ['iteration_id'])
    op.execute(sa.text("CREATE INDEX idx_suggestions_unapplied ON improvement_suggestions (iteration_id, was_applied) WHERE was_applied = FALSE"))


def downgrade() -> None:
    op.drop_table('improvement_suggestions')
    op.drop_table('keyword_analysis')
    op.drop_table('ats_iterations')
