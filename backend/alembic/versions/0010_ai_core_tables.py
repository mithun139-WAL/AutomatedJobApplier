"""Add agents, agent_runs, llm_responses, prompt_templates, prompt_versions tables + deferred FKs

Revision ID: 0010
Revises: 0009
Create Date: 2025-01-15 10:30:00.000000

Migration Type: Schema
Risk Level: High
Estimated Duration: 45 minutes
Tables Affected: agents, agent_runs, llm_responses, prompt_templates, prompt_versions
Requires Application Change: Yes
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0010'
down_revision: Union[str, None] = '0009'
branch_labels = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'agents',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('display_name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category', sa.String(100), nullable=False),
        sa.Column('version', sa.String(50), nullable=False),
        sa.Column('default_model', sa.String(255), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text("True"), nullable=False),
        sa.Column('config', postgresql.JSONB(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        sa.CheckConstraint("category IN ('resume', 'ats', 'matching', 'scraper', 'analytics', 'interview', 'research', 'orchestrator')", name='ck_agent_category'),
    )

    op.create_table(
        'agent_runs',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('agent_name', sa.String(255), nullable=False),
        sa.Column('agent_version', sa.String(50), nullable=True),
        sa.Column('workflow_id', sa.String(255), nullable=True),
        sa.Column('trigger_type', sa.String(100), nullable=True),
        sa.Column('trigger_source', sa.String(255), nullable=True),
        sa.Column('input_payload', postgresql.JSONB(), nullable=True),
        sa.Column('output_payload', postgresql.JSONB(), nullable=True),
        sa.Column('status', sa.String(50), server_default=sa.text("'pending'"), nullable=False),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('error_trace', sa.Text(), nullable=True),
        sa.Column('tokens_input', sa.Integer(), nullable=True),
        sa.Column('tokens_output', sa.Integer(), nullable=True),
        sa.Column('cost_usd', sa.Numeric(10, 6), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.Column('retries', sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('idx_agent_runs_user', 'agent_runs', ['user_id'])
    op.create_index('idx_agent_runs_agent', 'agent_runs', ['agent_name'])
    op.create_index('idx_agent_runs_status', 'agent_runs', ['status'])

    op.create_table(
        'llm_responses',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('agent_run_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('model_provider', sa.String(100), nullable=True),
        sa.Column('model_name', sa.String(255), nullable=True),
        sa.Column('system_prompt', sa.Text(), nullable=True),
        sa.Column('user_prompt', sa.Text(), nullable=True),
        sa.Column('response_text', sa.Text(), nullable=True),
        sa.Column('response_json', postgresql.JSONB(), nullable=True),
        sa.Column('tokens_input', sa.Integer(), nullable=True),
        sa.Column('tokens_output', sa.Integer(), nullable=True),
        sa.Column('cost_usd', sa.Numeric(10, 6), nullable=True),
        sa.Column('latency_ms', sa.Integer(), nullable=True),
        sa.Column('finish_reason', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(['agent_run_id'], ['agent_runs.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('idx_llm_responses_run', 'llm_responses', ['agent_run_id'])
    op.create_index('idx_llm_responses_user', 'llm_responses', ['user_id'])
    op.create_index('idx_llm_responses_model', 'llm_responses', ['model_name'])

    op.create_table(
        'prompt_templates',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category', sa.String(100), nullable=True),
        sa.Column('template_text', sa.Text(), nullable=False),
        sa.Column('variables', postgresql.JSONB(), nullable=True),
        sa.Column('model_provider', sa.String(100), nullable=True),
        sa.Column('model_name', sa.String(255), nullable=True),
        sa.Column('version', sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text("True"), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
    )
    op.create_index('idx_prompt_templates_name', 'prompt_templates', ['name'])

    op.create_table(
        'prompt_versions',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('prompt_template_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version_number', sa.Integer(), nullable=False),
        sa.Column('template_text', sa.Text(), nullable=False),
        sa.Column('system_prompt', sa.Text(), nullable=True),
        sa.Column('variables', postgresql.JSONB(), nullable=True),
        sa.Column('model_provider', sa.String(100), nullable=True),
        sa.Column('model_name', sa.String(255), nullable=True),
        sa.Column('max_tokens', sa.Integer(), nullable=True),
        sa.Column('temperature', sa.Numeric(3, 2), nullable=True),
        sa.Column('change_notes', sa.Text(), nullable=True),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(['prompt_template_id'], ['prompt_templates.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('prompt_template_id', 'version_number', name='uq_prompt_version'),
    )
    op.create_index('idx_prompt_versions_template', 'prompt_versions', ['prompt_template_id'])
    op.execute(sa.text("CREATE INDEX idx_prompt_versions_active ON prompt_versions (prompt_template_id, version_number)"))

    op.execute(sa.text("""
        ALTER TABLE ats_iterations 
        ADD CONSTRAINT fk_ats_iterations_agent_run 
        FOREIGN KEY (agent_run_id) REFERENCES agent_runs(id)
        DEFERRABLE INITIALLY DEFERRED
    """))

    op.execute(sa.text("""
        ALTER TABLE application_status_history 
        ADD CONSTRAINT fk_app_status_history_agent_run 
        FOREIGN KEY (agent_run_id) REFERENCES agent_runs(id)
        DEFERRABLE INITIALLY DEFERRED
    """))


def downgrade() -> None:
    op.execute(sa.text("ALTER TABLE application_status_history DROP CONSTRAINT IF EXISTS fk_app_status_history_agent_run"))
    op.execute(sa.text("ALTER TABLE ats_iterations DROP CONSTRAINT IF EXISTS fk_ats_iterations_agent_run"))

    op.drop_table('prompt_versions')
    op.drop_table('prompt_templates')
    op.drop_table('llm_responses')
    op.drop_table('agent_runs')
    op.drop_table('agents')
