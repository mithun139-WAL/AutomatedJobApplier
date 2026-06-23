"""analytics tables

Revision ID: 0014
Revises: 0013
Create Date: 2026-06-09 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0014'
down_revision = '0013'
branch_labels = None


def upgrade():
    # application_metrics
    op.create_table(
        'application_metrics',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('period_type', sa.String(50), nullable=False),
        sa.Column('period_start', sa.Date(), nullable=False),
        sa.Column('period_end', sa.Date(), nullable=False),
        sa.Column('total_jobs_found', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('total_jobs_matched', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('total_applications', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('applications_by_status', postgresql.JSONB(), nullable=True),
        sa.Column('avg_ats_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('callbacks_received', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('interviews_scheduled', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('offers_received', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('rejection_count', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('response_rate', sa.Numeric(5, 2), nullable=True),
        sa.Column('top_keywords', postgresql.JSONB(), nullable=True),
        sa.Column('best_performing_resume_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['best_performing_resume_id'], ['master_resumes.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'period_type', 'period_start', name='uq_metrics_user_period'),
    )
    op.create_index('idx_app_metrics_user', 'application_metrics', ['user_id'])

    # resume_metrics
    op.create_table(
        'resume_metrics',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('master_resume_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('period_type', sa.String(50), nullable=False),
        sa.Column('period_start', sa.Date(), nullable=False),
        sa.Column('period_end', sa.Date(), nullable=False),
        sa.Column('times_used', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('times_tailored', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('avg_ats_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('best_ats_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('avg_match_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('applications_count', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('callback_count', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('interview_count', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('offer_count', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('callback_rate', sa.Numeric(5, 2), nullable=True),
        sa.Column('total_versions', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('avg_iterations_to_approve', sa.Numeric(3, 1), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['master_resume_id'], ['master_resumes.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('master_resume_id', 'period_type', 'period_start', name='uq_resume_metrics'),
    )
    op.create_index('idx_resume_metrics_resume', 'resume_metrics', ['master_resume_id'])
    op.create_index('idx_resume_metrics_period', 'resume_metrics', ['period_start'])

    # ats_metrics
    op.create_table(
        'ats_metrics',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('period_type', sa.String(50), nullable=False),
        sa.Column('period_start', sa.Date(), nullable=False),
        sa.Column('period_end', sa.Date(), nullable=False),
        sa.Column('total_evaluations', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('total_optimization_runs', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('avg_initial_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('avg_final_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('avg_score_improvement', sa.Numeric(5, 2), nullable=True),
        sa.Column('best_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('worst_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('pass_rate', sa.Numeric(5, 2), nullable=True),
        sa.Column('avg_threshold', sa.Numeric(5, 2), nullable=True),
        sa.Column('avg_iterations_per_run', sa.Numeric(3, 1), nullable=True),
        sa.Column('max_iterations_reached_count', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('top_matched_keywords', postgresql.JSONB(), nullable=True),
        sa.Column('top_missing_keywords', postgresql.JSONB(), nullable=True),
        sa.Column('keyword_match_rate', sa.Numeric(5, 2), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'period_type', 'period_start', name='uq_ats_metrics'),
    )
    op.create_index('idx_ats_metrics_user', 'ats_metrics', ['user_id'])
    op.create_index('idx_ats_metrics_period', 'ats_metrics', ['period_start'])

    # interview_metrics
    op.create_table(
        'interview_metrics',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('period_type', sa.String(50), nullable=False),
        sa.Column('period_start', sa.Date(), nullable=False),
        sa.Column('period_end', sa.Date(), nullable=False),
        sa.Column('total_interviews', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('total_rounds', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('completed_interviews', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('offers_received', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('rejections_after_interview', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('withdrawn_after_interview', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('interview_to_offer_rate', sa.Numeric(5, 2), nullable=True),
        sa.Column('avg_rounds_per_interview', sa.Numeric(3, 1), nullable=True),
        sa.Column('pass_rate_by_round', postgresql.JSONB(), nullable=True),
        sa.Column('avg_technical_rating', sa.Numeric(3, 1), nullable=True),
        sa.Column('avg_communication_rating', sa.Numeric(3, 1), nullable=True),
        sa.Column('avg_overall_rating', sa.Numeric(3, 1), nullable=True),
        sa.Column('avg_days_to_first_round', sa.Numeric(5, 1), nullable=True),
        sa.Column('avg_days_to_offer', sa.Numeric(5, 1), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'period_type', 'period_start', name='uq_interview_metrics'),
    )
    op.create_index('idx_interview_metrics_user', 'interview_metrics', ['user_id'])
    op.create_index('idx_interview_metrics_period', 'interview_metrics', ['period_start'])

    # agent_metrics
    op.create_table(
        'agent_metrics',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('agent_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('period_type', sa.String(50), nullable=False),
        sa.Column('period_start', sa.Date(), nullable=False),
        sa.Column('period_end', sa.Date(), nullable=False),
        sa.Column('total_runs', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('successful_runs', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('failed_runs', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('avg_duration_ms', sa.Integer(), nullable=True),
        sa.Column('avg_retries', sa.Numeric(3, 1), nullable=True),
        sa.Column('total_tokens_input', sa.BigInteger(), nullable=False, server_default=sa.text('0')),
        sa.Column('total_tokens_output', sa.BigInteger(), nullable=False, server_default=sa.text('0')),
        sa.Column('total_cost_usd', sa.Numeric(14, 6), nullable=False, server_default=sa.text('0')),
        sa.Column('avg_cost_per_run', sa.Numeric(10, 6), nullable=True),
        sa.Column('cost_by_provider', postgresql.JSONB(), nullable=True),
        sa.Column('runs_with_errors', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('error_rate', sa.Numeric(5, 4), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['agent_id'], ['agents.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'agent_id', 'period_type', 'period_start', name='uq_agent_metrics'),
    )
    op.create_index('idx_agent_metrics_user', 'agent_metrics', ['user_id'])
    op.create_index('idx_agent_metrics_period', 'agent_metrics', ['period_start'])
    op.execute(sa.text(
        "CREATE INDEX idx_agent_metrics_cost ON agent_metrics (user_id, period_start) WHERE total_cost_usd > 0"
    ))


def downgrade():
    op.drop_table('agent_metrics')
    op.drop_table('interview_metrics')
    op.drop_table('ats_metrics')
    op.drop_table('resume_metrics')
    op.drop_table('application_metrics')
