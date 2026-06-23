"""Add interview, interview_rounds, interview_feedback, interview_notes tables

Revision ID: 0009
Revises: 0008
Create Date: 2025-01-15 10:00:00.000000

Migration Type: Schema
Risk Level: High
Estimated Duration: 30 minutes
Tables Affected: interviews, interview_rounds, interview_feedback, interview_notes
Requires Application Change: Yes
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0009'
down_revision: Union[str, None] = '0008'
branch_labels = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'interviews',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('application_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('total_rounds', sa.Integer(), nullable=True),
        sa.Column('current_round', sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column('overall_status', sa.String(100), nullable=True),
        sa.Column('company_research', postgresql.JSONB(), nullable=True),
        sa.Column('interview_prep', postgresql.JSONB(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(['application_id'], ['applications.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('application_id', name='uq_interview_application'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('idx_interviews_app', 'interviews', ['application_id'])
    op.create_index('idx_interviews_user', 'interviews', ['user_id'])

    op.create_table(
        'interview_rounds',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('interview_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('round_number', sa.Integer(), nullable=False),
        sa.Column('round_type', sa.String(100), nullable=False),
        sa.Column('round_label', sa.String(255), nullable=True),
        sa.Column('interviewer_name', sa.String(255), nullable=True),
        sa.Column('interviewer_title', sa.String(255), nullable=True),
        sa.Column('scheduled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('duration_minutes', sa.Integer(), nullable=True),
        sa.Column('status', sa.String(50), server_default=sa.text("'scheduled'"), nullable=False),
        sa.Column('platform', sa.String(100), nullable=True),
        sa.Column('meeting_link', sa.Text(), nullable=True),
        sa.Column('topics_covered', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('prep_notes', sa.Text(), nullable=True),
        sa.Column('actual_questions', postgresql.JSONB(), nullable=True),
        sa.Column('feedback', sa.Text(), nullable=True),
        sa.Column('outcome', sa.String(100), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(['interview_id'], ['interviews.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('idx_rounds_interview', 'interview_rounds', ['interview_id'])
    op.create_index('idx_rounds_status', 'interview_rounds', ['status'])

    op.create_table(
        'interview_feedback',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('interview_round_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('feedback_source', sa.String(100), server_default=sa.text("'self'"), nullable=False),
        sa.Column('technical_rating', sa.Integer(), nullable=True),
        sa.Column('communication_rating', sa.Integer(), nullable=True),
        sa.Column('cultural_fit_rating', sa.Integer(), nullable=True),
        sa.Column('overall_rating', sa.Integer(), nullable=True),
        sa.Column('strengths', postgresql.JSONB(), nullable=True),
        sa.Column('areas_for_improvement', postgresql.JSONB(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(['interview_round_id'], ['interview_rounds.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('technical_rating BETWEEN 1 AND 5', name='valid_technical_rating'),
        sa.CheckConstraint('communication_rating BETWEEN 1 AND 5', name='valid_communication_rating'),
        sa.CheckConstraint('cultural_fit_rating BETWEEN 1 AND 5', name='valid_cultural_fit_rating'),
        sa.CheckConstraint('overall_rating BETWEEN 1 AND 5', name='valid_overall_rating'),
    )
    op.create_index('idx_feedback_round', 'interview_feedback', ['interview_round_id'])

    op.create_table(
        'interview_notes',
        sa.Column('id', sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column('interview_round_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('note_type', sa.String(50), server_default=sa.text("'general'"), nullable=False),
        sa.Column('title', sa.String(255), nullable=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('is_private', sa.Boolean(), server_default=sa.text("True"), nullable=False),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(['interview_round_id'], ['interview_rounds.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("note_type IN ('general', 'technical', 'behavioral', 'offer', 'follow_up', 'company', 'prep')", name='ck_note_type'),
    )
    op.create_index('idx_notes_round', 'interview_notes', ['interview_round_id'])
    op.create_index('idx_notes_type', 'interview_notes', ['interview_round_id', 'note_type'])


def downgrade() -> None:
    op.drop_table('interview_notes')
    op.drop_table('interview_feedback')
    op.drop_table('interview_rounds')
    op.drop_table('interviews')
