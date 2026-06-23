"""jobs: Create companies, job_sources, jobs, saved_jobs, rejected_jobs, user_blacklisted_companies

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-09

Migration Type: Schema Creation
Risk Level: High
Estimated Duration: 45 seconds
Tables Affected: companies, job_sources, jobs, saved_jobs, rejected_jobs, user_blacklisted_companies
Requires Application Change: Yes
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic.operations import soft_delete, audit_columns, indexes

revision: str = '0002'
down_revision: Union[str, None] = '0001'
branch_labels = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'companies',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('normalized_name', sa.String(255), nullable=False),
        sa.Column('website', sa.String(500), nullable=True),
        sa.Column('logo_url', sa.String(500), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('industry', sa.String(255), nullable=True),
        sa.Column('headquarters', sa.String(255), nullable=True),
        sa.Column('size_range', sa.String(100), nullable=True),
        sa.Column('founded_year', sa.Integer(), nullable=True),
        sa.Column('linkedin_url', sa.String(500), nullable=True),
        sa.Column('glassdoor_id', sa.String(255), nullable=True),
        sa.Column('indeed_id', sa.String(255), nullable=True),
        sa.Column('crunchbase_url', sa.String(500), nullable=True),
        sa.Column('is_confirmed', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('normalized_name', name='uq_companies_normalized_name'),
    )
    op.execute(sa.text(
        "CREATE INDEX IF NOT EXISTS idx_companies_name_fts ON companies USING GIN (name gin_trgm_ops)"
    ))

    op.create_table(
        'job_sources',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('display_name', sa.String(100), nullable=False),
        sa.Column('base_url', sa.String(500), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('scraper_type', sa.String(50), nullable=True),
        sa.Column('rate_limit', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('name', name='uq_job_sources_name'),
    )

    op.create_table(
        'jobs',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('external_id', sa.String(500), nullable=True),
        sa.Column('source', sa.String(50), nullable=False),
        sa.Column('source_url', sa.Text(), nullable=False),
        sa.Column('company_name', sa.String(255), nullable=False),
        sa.Column('company_website', sa.String(500), nullable=True),
        sa.Column('company_logo_url', sa.String(500), nullable=True),
        sa.Column('company_size', sa.String(100), nullable=True),
        sa.Column('company_industry', sa.String(255), nullable=True),
        sa.Column('role_title', sa.String(255), nullable=False),
        sa.Column('role_level', sa.String(100), nullable=True),
        sa.Column('department', sa.String(255), nullable=True),
        sa.Column('location', sa.String(255), nullable=True),
        sa.Column('work_mode', sa.String(50), nullable=True),
        sa.Column('employment_type', sa.String(50), nullable=True),
        sa.Column('salary_min', sa.Integer(), nullable=True),
        sa.Column('salary_max', sa.Integer(), nullable=True),
        sa.Column('salary_currency', sa.String(10), nullable=False, server_default=sa.text("'USD'")),
        sa.Column('description_raw', sa.Text(), nullable=True),
        sa.Column('description_md', sa.Text(), nullable=True),
        sa.Column('requirements', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('responsibilities', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('tech_stack', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('benefits', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('posted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('status', sa.String(50), nullable=False, server_default=sa.text("'active'")),
        sa.Column('is_duplicate', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('duplicate_of', postgresql.UUID(as_uuid=True), sa.ForeignKey('jobs.id'), nullable=True),
        sa.Column('scraped_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by', sa.String(50), nullable=True),
        sa.Column('updated_by', sa.String(50), nullable=True),
        sa.UniqueConstraint('source', 'external_id', 'user_id', name='uq_job_source_ext_user'),
    )
    op.execute(sa.text(
        "CREATE INDEX IF NOT EXISTS idx_jobs_tech_stack ON jobs USING GIN (tech_stack)"
    ))
    op.execute(sa.text(
        "CREATE INDEX IF NOT EXISTS idx_jobs_active_user ON jobs (user_id, status) WHERE deleted_at IS NULL"
    ))
    op.execute(sa.text(
        "CREATE INDEX IF NOT EXISTS idx_jobs_description_fts ON jobs USING GIN (description_md gin_trgm_ops)"
    ))
    op.create_index('idx_jobs_user_id', 'jobs', ['user_id'])
    op.create_index('idx_jobs_company_name', 'jobs', ['company_name'])
    op.create_index('idx_jobs_role_title', 'jobs', ['role_title'])
    op.create_index('idx_jobs_status', 'jobs', ['status'])

    op.create_table(
        'saved_jobs',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('job_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('jobs.id', ondelete='CASCADE'), nullable=False),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint('user_id', 'job_id', name='uq_saved_job'),
    )
    op.execute(sa.text(
        "CREATE INDEX IF NOT EXISTS idx_saved_jobs_user ON saved_jobs (user_id) WHERE deleted_at IS NULL"
    ))

    op.create_table(
        'rejected_jobs',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('job_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('jobs.id', ondelete='CASCADE'), nullable=False),
        sa.Column('reason', sa.String(255), nullable=True),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint('user_id', 'job_id', name='uq_rejected_job'),
    )
    op.execute(sa.text(
        "CREATE INDEX IF NOT EXISTS idx_rejected_jobs_user ON rejected_jobs (user_id) WHERE deleted_at IS NULL"
    ))

    op.create_table(
        'user_blacklisted_companies',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('company_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('reason', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('user_id', 'company_id', name='uq_user_blacklist'),
    )


def downgrade() -> None:
    op.drop_table('user_blacklisted_companies')
    op.drop_table('rejected_jobs')
    op.drop_table('saved_jobs')
    op.drop_table('jobs')
    op.drop_table('job_sources')
    op.drop_table('companies')
