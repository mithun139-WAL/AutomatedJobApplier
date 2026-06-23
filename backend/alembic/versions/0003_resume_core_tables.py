"""resume: Create master_resumes, resume_files, resume_versions, resume_embeddings

Revision ID: 0003
Revises: 0002
Create Date: 2026-06-09

Migration Type: Schema Creation
Risk Level: High
Estimated Duration: 30 seconds
Tables Affected: master_resumes, resume_files, resume_versions, resume_embeddings
Requires Application Change: Yes
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic.operations import soft_delete, audit_columns, indexes

revision: str = '0003'
down_revision: Union[str, None] = '0002'
branch_labels = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'master_resumes',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('is_default', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('content_markdown', sa.Text(), nullable=True),
        sa.Column('content_json', postgresql.JSONB, nullable=True),
        sa.Column('raw_text', sa.Text(), nullable=True),
        sa.Column('parsing_status', sa.String(50), nullable=False, server_default=sa.text("'pending'")),
        sa.Column('parsed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by', sa.String(50), nullable=True),
        sa.Column('updated_by', sa.String(50), nullable=True),
        sa.CheckConstraint(
            "parsing_status IN ('pending', 'processing', 'completed', 'failed')",
            name='valid_parsing_status',
        ),
    )
    op.create_index('idx_master_resumes_user', 'master_resumes', ['user_id'])

    op.create_table(
        'resume_files',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('resume_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('master_resumes.id', ondelete='CASCADE'), nullable=False),
        sa.Column('file_type', sa.String(50), nullable=False),
        sa.Column('s3_bucket', sa.String(255), nullable=False),
        sa.Column('s3_key', sa.String(500), nullable=False),
        sa.Column('file_size', sa.Integer(), nullable=True),
        sa.Column('mime_type', sa.String(100), nullable=True),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('idx_resume_files_resume', 'resume_files', ['resume_id'])

    op.create_table(
        'resume_versions',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('master_resume_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('master_resumes.id', ondelete='CASCADE'), nullable=False),
        sa.Column('job_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('jobs.id', ondelete='SET NULL'), nullable=True),
        sa.Column('version_number', sa.Integer(), nullable=False),
        sa.Column('version_label', sa.String(255), nullable=True),
        sa.Column('status', sa.String(50), nullable=False, server_default=sa.text("'draft'")),
        sa.Column('content_markdown', sa.Text(), nullable=True),
        sa.Column('content_json', postgresql.JSONB, nullable=True),
        sa.Column('tailoring_notes', sa.Text(), nullable=True),
        sa.Column('is_approved', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('approved_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('s3_pdf_key', sa.String(500), nullable=True),
        sa.Column('s3_markdown_key', sa.String(500), nullable=True),
        sa.Column('ats_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by', sa.String(50), nullable=True),
        sa.Column('updated_by', sa.String(50), nullable=True),
        sa.UniqueConstraint('master_resume_id', 'job_id', 'version_number', name='uq_resume_version_per_job'),
    )
    op.create_index('idx_resume_versions_master', 'resume_versions', ['master_resume_id'])
    op.create_index('idx_resume_versions_job', 'resume_versions', ['job_id'])
    op.create_index('idx_resume_versions_status', 'resume_versions', ['status'])
    op.create_index('idx_resume_versions_ats', 'resume_versions', ['ats_score'])

    op.create_table(
        'resume_embeddings',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), primary_key=True, nullable=False),
        sa.Column('resume_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('resume_versions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('embedding_model', sa.String(255), nullable=True),
        sa.Column('qdrant_collection', sa.String(255), nullable=True),
        sa.Column('qdrant_point_id', sa.UUID(), nullable=True),
        sa.Column('embedding_dims', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('idx_resume_embeddings_version', 'resume_embeddings', ['resume_version_id'])
    op.create_index('idx_resume_embeddings_qdrant', 'resume_embeddings', ['qdrant_point_id'])


def downgrade() -> None:
    op.drop_table('resume_embeddings')
    op.drop_table('resume_versions')
    op.drop_table('resume_files')
    op.drop_table('master_resumes')
