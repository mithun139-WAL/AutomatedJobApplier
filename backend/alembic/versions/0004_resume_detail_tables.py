"""resume: Create resume_sections, resume_experience, resume_projects, resume_education, resume_skills, resume_version_history

Revision ID: 0004
Revises: 0003
Create Date: 2026-06-09

Migration Type: Schema Creation
Risk Level: High
Estimated Duration: 30 seconds
Tables Affected: resume_sections, resume_experience, resume_projects, resume_education, resume_skills, resume_version_history
Requires Application Change: Yes
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic.operations import soft_delete, audit_columns, indexes

revision: str = '0004'
down_revision: Union[str, None] = '0003'
branch_labels = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'resume_sections',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('resume_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_versions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('section_type', sa.String(50), nullable=False),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('content_markdown', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('resume_version_id', 'section_type', name='uq_resume_section'),
    )
    op.create_index('idx_resume_sections_version', 'resume_sections', ['resume_version_id'])
    op.create_index('idx_resume_sections_type', 'resume_sections', ['section_type'])

    op.create_table(
        'resume_experience',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('resume_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_versions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('section_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_sections.id', ondelete='SET NULL'), nullable=True),
        sa.Column('company_name', sa.String(255), nullable=False),
        sa.Column('company_url', sa.String(500), nullable=True),
        sa.Column('company_location', sa.String(255), nullable=True),
        sa.Column('role_title', sa.String(255), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('is_current', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('achievements', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('technologies', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.CheckConstraint(
            'end_date IS NULL OR end_date >= start_date',
            name='ck_experience_dates',
        ),
    )
    op.create_index('idx_resume_exp_version', 'resume_experience', ['resume_version_id'])
    op.create_index('idx_resume_exp_company', 'resume_experience', ['company_name'])
    op.execute(sa.text(
        "CREATE INDEX IF NOT EXISTS idx_resume_exp_technologies ON resume_experience USING GIN (technologies)"
    ))

    op.create_table(
        'resume_projects',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('resume_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_versions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('section_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_sections.id', ondelete='SET NULL'), nullable=True),
        sa.Column('project_name', sa.String(255), nullable=False),
        sa.Column('project_url', sa.String(500), nullable=True),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('technologies', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('start_date', sa.Date(), nullable=True),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('is_current', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('highlights', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('idx_resume_projects_version', 'resume_projects', ['resume_version_id'])
    op.execute(sa.text(
        "CREATE INDEX IF NOT EXISTS idx_resume_projects_tech ON resume_projects USING GIN (technologies)"
    ))

    op.create_table(
        'resume_education',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('resume_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_versions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('section_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_sections.id', ondelete='SET NULL'), nullable=True),
        sa.Column('institution_name', sa.String(255), nullable=False),
        sa.Column('degree', sa.String(255), nullable=True),
        sa.Column('field_of_study', sa.String(255), nullable=True),
        sa.Column('start_date', sa.Date(), nullable=True),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('gpa', sa.Numeric(3, 2), nullable=True),
        sa.Column('achievements', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.CheckConstraint(
            'gpa IS NULL OR (gpa >= 0.0 AND gpa <= 4.0)',
            name='ck_education_gpa',
        ),
    )
    op.create_index('idx_resume_edu_version', 'resume_education', ['resume_version_id'])

    op.create_table(
        'resume_skills',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('resume_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_versions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('section_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_sections.id', ondelete='SET NULL'), nullable=True),
        sa.Column('skill_name', sa.String(255), nullable=False),
        sa.Column('proficiency', sa.String(50), nullable=True),
        sa.Column('years_used', sa.Numeric(4, 1), nullable=True),
        sa.Column('is_highlighted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('resume_version_id', 'skill_name', name='uq_resume_skill'),
    )
    op.create_index('idx_resume_skills_version', 'resume_skills', ['resume_version_id'])
    op.create_index('idx_resume_skills_name', 'resume_skills', ['skill_name'])
    op.execute(sa.text(
        "CREATE INDEX IF NOT EXISTS idx_resume_skills_highlighted ON resume_skills (resume_version_id) WHERE is_highlighted = TRUE"
    ))

    op.create_table(
        'resume_version_history',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('resume_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_versions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('previous_status', sa.String(50), nullable=True),
        sa.Column('new_status', sa.String(50), nullable=False),
        sa.Column('change_reason', sa.String(255), nullable=True),
        sa.Column('ats_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('metadata_json', postgresql.JSONB, nullable=True),
        sa.Column('created_by', sa.String(50), nullable=False, server_default=sa.text("'system'")),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('idx_version_history_version', 'resume_version_history', ['resume_version_id'])
    op.create_index('idx_version_history_created', 'resume_version_history', ['resume_version_id', 'created_at'])


def downgrade() -> None:
    op.drop_table('resume_version_history')
    op.drop_table('resume_skills')
    op.drop_table('resume_education')
    op.drop_table('resume_projects')
    op.drop_table('resume_experience')
    op.drop_table('resume_sections')
