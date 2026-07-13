"""add hiring_agent_scores to ats_evaluations

Revision ID: 0018_hiring_agent_scores
Revises: 0017_database_optimization_indexes
Create Date: 2026-06-25

Adds three new columns to ats_evaluations:
  - hiring_agent_scores (JSONB): Full hiring-agent category evaluation result
  - github_username (VARCHAR): GitHub username used for enrichment
  - github_enriched (BOOLEAN): Flag indicating GitHub enrichment was performed
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = "0018_hiring_agent_scores"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "ats_evaluations",
        sa.Column("hiring_agent_scores", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "ats_evaluations",
        sa.Column("github_username", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "ats_evaluations",
        sa.Column(
            "github_enriched",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    # Index for querying evaluations that have hiring-agent scores
    op.create_index(
        "idx_ats_evaluations_has_hiring_scores",
        "ats_evaluations",
        ["hiring_agent_scores"],
        unique=False,
        postgresql_where=sa.text("hiring_agent_scores IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "idx_ats_evaluations_has_hiring_scores",
        table_name="ats_evaluations",
    )
    op.drop_column("ats_evaluations", "github_enriched")
    op.drop_column("ats_evaluations", "github_username")
    op.drop_column("ats_evaluations", "hiring_agent_scores")
