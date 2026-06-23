"""Create application core tables: applications, application_events

Revision ID: 0007
Revises: 0006
Create Date: 2026-06-09

Migration Type: schema
Risk Level: high
Estimated Duration: 5 minutes
Tables Affected: applications, application_events
Requires Application Change: true
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0007'
down_revision: Union[str, None] = '0006'
branch_labels = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('applications',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('job_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('jobs.id'), nullable=False),
        sa.Column('resume_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_versions.id', ondelete='SET NULL'), nullable=True),
        sa.Column('cover_letter', sa.Text(), nullable=True),
        sa.Column('cover_letter_s3_key', sa.String(500), nullable=True),
        sa.Column('status', sa.String(50), server_default=sa.text("'saved'"), nullable=False),
        sa.Column('applied_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('applied_via', sa.String(255), nullable=True),
        sa.Column('application_url', sa.Text(), nullable=True),
        sa.Column('referral_name', sa.String(255), nullable=True),
        sa.Column('ats_score_at_apply', sa.Numeric(5, 2), nullable=True),
        sa.Column('follow_up_date', sa.Date(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint('user_id', 'job_id', name='uq_application_user_job'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table('application_events',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('application_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('applications.id', ondelete='CASCADE'), nullable=False),
        sa.Column('event_type', sa.String(100), nullable=False),
        sa.Column('from_status', sa.String(50), nullable=True),
        sa.Column('to_status', sa.String(50), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('metadata_json', postgresql.JSONB(), nullable=True),
        sa.Column('occurred_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column('created_by', sa.String(255), server_default=sa.text("'user'"), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_index('idx_apps_user', 'applications', ['user_id'])
    op.create_index('idx_apps_job', 'applications', ['job_id'])
    op.create_index('idx_apps_status', 'applications', ['status'])
    op.create_index('idx_app_events_app', 'application_events', ['application_id'])
    op.create_index('idx_app_events_type', 'application_events', ['event_type'])


def downgrade() -> None:
    op.drop_table('application_events')
    op.drop_table('applications')
