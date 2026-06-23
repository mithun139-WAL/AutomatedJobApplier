"""Create application detail tables: application_status_history, application_documents

Revision ID: 0008
Revises: 0007
Create Date: 2026-06-09

Migration Type: schema
Risk Level: high
Estimated Duration: 5 minutes
Tables Affected: application_status_history, application_documents
Requires Application Change: true
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0008'
down_revision: Union[str, None] = '0007'
branch_labels = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('application_status_history',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('application_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('applications.id', ondelete='CASCADE'), nullable=False),
        sa.Column('from_status', sa.String(50), nullable=True),
        sa.Column('to_status', sa.String(50), nullable=False),
        sa.Column('changed_by', sa.String(50), server_default=sa.text("'user'"), nullable=False),
        sa.Column('changed_by_user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('agent_run_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('metadata_json', postgresql.JSONB(), nullable=True),
        sa.Column('occurred_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table('application_documents',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('application_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('applications.id', ondelete='CASCADE'), nullable=False),
        sa.Column('document_type', sa.String(50), nullable=False),
        sa.Column('filename', sa.String(255), nullable=False),
        sa.Column('s3_bucket', sa.String(255), nullable=False),
        sa.Column('s3_key', sa.String(500), nullable=False),
        sa.Column('mime_type', sa.String(100), nullable=True),
        sa.Column('file_size', sa.Integer(), nullable=True),
        sa.Column('checksum', sa.String(64), nullable=True),
        sa.Column('is_submitted', sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint('application_id', 'document_type', 's3_key', name='uq_application_document'),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_index('idx_status_history_app', 'application_status_history', ['application_id'])
    op.create_index('idx_status_history_to_status', 'application_status_history', ['to_status'])
    op.create_index('idx_status_history_timing', 'application_status_history', ['application_id', 'occurred_at'])
    op.create_index('idx_documents_app', 'application_documents', ['application_id'])
    op.create_index('idx_documents_type', 'application_documents', ['application_id', 'document_type'])


def downgrade() -> None:
    op.drop_table('application_documents')
    op.drop_table('application_status_history')
