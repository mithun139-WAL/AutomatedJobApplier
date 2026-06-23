"""Add job_matches table

Revision ID: 0012
Revises: 0011
Create Date: 2025-01-15 11:30:00.000000

Migration Type: Schema
Risk Level: Medium
Estimated Duration: 15 minutes
Tables Affected: job_matches
Requires Application Change: Yes
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0012'
down_revision: Union[str, None] = '0011'
branch_labels = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'job_matches',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('job_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('master_resume_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('match_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('match_reasons', postgresql.JSONB(), nullable=True),
        sa.Column('match_gaps', postgresql.JSONB(), nullable=True),
        sa.Column('is_reviewed', sa.Boolean(), server_default=sa.text("False"), nullable=False),
        sa.Column('is_interested', sa.Boolean(), nullable=True),
        sa.Column('user_notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['job_id'], ['jobs.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['master_resume_id'], ['master_resumes.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'job_id', 'master_resume_id', name='uq_job_match_user_job_resume'),
    )
    op.create_index('idx_job_matches_user', 'job_matches', ['user_id'])
    op.create_index('idx_job_matches_job', 'job_matches', ['job_id'])
    op.create_index('idx_job_matches_score', 'job_matches', ['match_score'])


def downgrade() -> None:
    op.drop_table('job_matches')
