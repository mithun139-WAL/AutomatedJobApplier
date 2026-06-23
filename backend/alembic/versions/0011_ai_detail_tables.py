"""Add execution_logs, evaluation_results tables

Revision ID: 0011
Revises: 0010
Create Date: 2025-01-15 11:00:00.000000

Migration Type: Schema
Risk Level: High
Estimated Duration: 20 minutes
Tables Affected: execution_logs, evaluation_results
Requires Application Change: Yes
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0011'
down_revision: Union[str, None] = '0010'
branch_labels = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'execution_logs',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('agent_run_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('parent_log_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('step_number', sa.Integer(), nullable=False),
        sa.Column('step_name', sa.String(255), nullable=False),
        sa.Column('step_type', sa.String(100), nullable=False),
        sa.Column('status', sa.String(50), server_default=sa.text("'running'"), nullable=False),
        sa.Column('input_data', postgresql.JSONB(), nullable=True),
        sa.Column('output_data', postgresql.JSONB(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.Column('tokens_used', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(['agent_run_id'], ['agent_runs.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['parent_log_id'], ['execution_logs.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("status IN ('running', 'completed', 'failed', 'skipped')", name='ck_exec_log_status'),
        sa.CheckConstraint("step_type IN ('llm_call', 'api_call', 'data_transform', 'decision', 'db_write', 'file_read', 'file_write')", name='ck_exec_log_type'),
    )
    op.create_index('idx_exec_logs_run', 'execution_logs', ['agent_run_id'])
    op.execute(sa.text("CREATE INDEX idx_exec_logs_parent ON execution_logs (parent_log_id) WHERE parent_log_id IS NOT NULL"))
    op.create_index('idx_exec_logs_type', 'execution_logs', ['agent_run_id', 'step_type'])

    op.create_table(
        'evaluation_results',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('agent_run_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('ats_evaluation_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('evaluation_type', sa.String(50), nullable=False),
        sa.Column('score', sa.Numeric(5, 2), nullable=False),
        sa.Column('score_breakdown', postgresql.JSONB(), nullable=True),
        sa.Column('raw_output', sa.Text(), nullable=True),
        sa.Column('confidence_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(['agent_run_id'], ['agent_runs.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['ats_evaluation_id'], ['ats_evaluations.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("evaluation_type IN ('ats', 'quality', 'relevance', 'format', 'keyword', 'custom')", name='ck_eval_type'),
    )
    op.create_index('idx_eval_results_run', 'evaluation_results', ['agent_run_id'])
    op.create_index('idx_eval_results_ats', 'evaluation_results', ['ats_evaluation_id'])
    op.create_index('idx_eval_results_score', 'evaluation_results', ['score'])


def downgrade() -> None:
    op.drop_table('evaluation_results')
    op.drop_table('execution_logs')
