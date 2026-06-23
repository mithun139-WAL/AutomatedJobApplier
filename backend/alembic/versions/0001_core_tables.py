"""core: Create tenants, users, user_profiles, user_preferences, user_skills

Revision ID: 0001
Revises: None
Create Date: 2026-06-09

Migration Type: Schema Creation
Risk Level: High
Estimated Duration: 30 seconds
Tables Affected: tenants, users, user_profiles, user_preferences, user_skills
Requires Application Change: Yes
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic.operations import soft_delete, audit_columns, indexes

revision: str = '0001'
down_revision: Union[str, None] = None
branch_labels = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'tenants',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('slug', sa.String(100), nullable=False),
        sa.Column('plan_type', sa.String(50), nullable=False, server_default=sa.text("'free'")),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('settings', postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by', sa.String(50), nullable=True),
        sa.Column('updated_by', sa.String(50), nullable=True),
        sa.UniqueConstraint('slug', name='uq_tenants_slug'),
    )
    op.execute(sa.text(
        "CREATE INDEX IF NOT EXISTS idx_tenants_slug ON tenants (slug) WHERE deleted_at IS NULL"
    ))
    op.create_index('idx_tenants_plan', 'tenants', ['plan_type'])

    op.create_table(
        'users',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.id', ondelete='SET NULL'), nullable=True),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(255), nullable=True),
        sa.Column('avatar_url', sa.String(500), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('is_verified', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('is_superuser', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('locale', sa.String(10), nullable=False, server_default=sa.text("'en'")),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by', sa.String(50), nullable=True),
        sa.Column('updated_by', sa.String(50), nullable=True),
        sa.UniqueConstraint('tenant_id', 'email', name='uq_user_tenant_email'),
        sa.CheckConstraint(
            "email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$'",
            name='users_email_format',
        ),
    )
    op.create_index('idx_users_tenant', 'users', ['tenant_id'])
    op.create_index('idx_users_email', 'users', ['email'])
    op.execute(sa.text(
        "CREATE INDEX IF NOT EXISTS idx_users_active ON users (is_active) WHERE deleted_at IS NULL"
    ))

    op.create_table(
        'user_profiles',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('headline', sa.String(500), nullable=True),
        sa.Column('bio', sa.Text(), nullable=True),
        sa.Column('location', sa.String(255), nullable=True),
        sa.Column('target_role', sa.String(255), nullable=True),
        sa.Column('target_industries', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('target_locations', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('years_of_experience', sa.Integer(), nullable=True),
        sa.Column('current_company', sa.String(255), nullable=True),
        sa.Column('current_role', sa.String(255), nullable=True),
        sa.Column('linkedin_url', sa.String(500), nullable=True),
        sa.Column('github_url', sa.String(500), nullable=True),
        sa.Column('portfolio_url', sa.String(500), nullable=True),
        sa.Column('skills', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('user_id', name='uq_user_profiles_user_id'),
    )

    op.create_table(
        'user_preferences',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('job_alert_frequency', sa.String(50), nullable=False, server_default=sa.text("'daily'")),
        sa.Column('min_ats_score', sa.Integer(), nullable=False, server_default=sa.text('75')),
        sa.Column('auto_apply_enabled', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('max_daily_applications', sa.Integer(), nullable=False, server_default=sa.text('10')),
        sa.Column('preferred_job_types', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('salary_min', sa.Integer(), nullable=True),
        sa.Column('salary_max', sa.Integer(), nullable=True),
        sa.Column('preferred_company_sizes', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('blacklisted_companies', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('notification_channels', postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('user_id', name='uq_user_preferences_user_id'),
        sa.CheckConstraint(
            'min_ats_score >= 0 AND min_ats_score <= 100',
            name='valid_ats_threshold',
        ),
    )

    op.create_table(
        'user_skills',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('skill_name', sa.String(255), nullable=False),
        sa.Column('proficiency', sa.String(50), nullable=True),
        sa.Column('years_used', sa.Integer(), nullable=True),
        sa.Column('is_top_skill', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('user_id', 'skill_name', name='uq_user_skill'),
    )
    op.create_index('idx_user_skills_name', 'user_skills', ['skill_name'])
    op.create_index('idx_user_skills_proficiency', 'user_skills', ['proficiency'])


def downgrade() -> None:
    op.drop_table('user_skills')
    op.drop_table('user_preferences')
    op.drop_table('user_profiles')
    op.drop_table('users')
    op.drop_table('tenants')
