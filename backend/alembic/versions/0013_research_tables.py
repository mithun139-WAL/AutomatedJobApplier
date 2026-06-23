"""research tables

Revision ID: 0013
Revises: 0012
Create Date: 2026-06-09 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0013'
down_revision = '0012'
branch_labels = None


def upgrade():
    # company_research
    op.create_table(
        'company_research',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('company_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('interview_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('research_type', sa.String(50), nullable=False, server_default=sa.text("'standard'")),
        sa.Column('company_overview', sa.Text(), nullable=True),
        sa.Column('mission', sa.Text(), nullable=True),
        sa.Column('products', postgresql.JSONB(), nullable=True),
        sa.Column('tech_stack', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('culture', sa.Text(), nullable=True),
        sa.Column('recent_news', postgresql.JSONB(), nullable=True),
        sa.Column('glassdoor_review', postgresql.JSONB(), nullable=True),
        sa.Column('linkedin_insights', postgresql.JSONB(), nullable=True),
        sa.Column('typical_interview_process', sa.Text(), nullable=True),
        sa.Column('known_salary_range', postgresql.JSONB(), nullable=True),
        sa.Column('freshness_score', sa.Integer(), nullable=False, server_default=sa.text('100')),
        sa.Column('is_verified', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('agent_run_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['interview_id'], ['interviews.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['agent_run_id'], ['agent_runs.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("research_type IN ('quick', 'standard', 'deep')", name='ck_research_type'),
    )
    op.create_index('idx_company_research_company', 'company_research', ['company_id'])
    op.execute(sa.text(
        'CREATE INDEX idx_company_research_freshness ON company_research USING btree (company_id, freshness_score)'
    ))
    op.execute(sa.text(
        'CREATE INDEX idx_company_research_created ON company_research USING btree (company_id, created_at)'
    ))

    # interview_preparation
    op.create_table(
        'interview_preparation',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('interview_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('key_topics', postgresql.JSONB(), nullable=True),
        sa.Column('expected_questions', postgresql.JSONB(), nullable=True),
        sa.Column('behavioral_stories', postgresql.JSONB(), nullable=True),
        sa.Column('questions_to_ask', postgresql.JSONB(), nullable=True),
        sa.Column('recommended_readings', postgresql.JSONB(), nullable=True),
        sa.Column('practice_exercises', postgresql.JSONB(), nullable=True),
        sa.Column('confidence_areas', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('improvement_areas', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('agent_run_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_complete', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['interview_id'], ['interviews.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['agent_run_id'], ['agent_runs.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('interview_id'),
    )
    op.create_index('idx_interview_prep_interview', 'interview_preparation', ['interview_id'])
    op.create_index('idx_interview_prep_user', 'interview_preparation', ['user_id'])

    # market_intelligence
    op.create_table(
        'market_intelligence',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('role_title', sa.String(255), nullable=False),
        sa.Column('role_level', sa.String(100), nullable=True),
        sa.Column('company_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('industry', sa.String(255), nullable=True),
        sa.Column('location', sa.String(255), nullable=True),
        sa.Column('salary_min', sa.Integer(), nullable=True),
        sa.Column('salary_max', sa.Integer(), nullable=True),
        sa.Column('salary_median', sa.Integer(), nullable=True),
        sa.Column('salary_currency', sa.String(10), nullable=False, server_default=sa.text("'USD'")),
        sa.Column('data_points', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('jobs_count', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('applications_per_job', sa.Numeric(5, 2), nullable=True),
        sa.Column('avg_match_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('top_skills', postgresql.JSONB(), nullable=True),
        sa.Column('data_period_start', sa.Date(), nullable=False),
        sa.Column('data_period_end', sa.Date(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('role_title', 'role_level', 'company_id', 'data_period_start', name='uq_market_intelligence'),
    )
    op.create_index('idx_market_intel_role', 'market_intelligence', ['role_title'])
    op.create_index('idx_market_intel_industry', 'market_intelligence', ['industry'])
    op.create_index('idx_market_intel_period', 'market_intelligence', ['data_period_start', 'data_period_end'])


def downgrade():
    op.drop_table('market_intelligence')
    op.drop_table('interview_preparation')
    op.drop_table('company_research')
