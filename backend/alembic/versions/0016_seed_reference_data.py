"""seed reference data

Revision ID: 0016
Revises: 0015
Create Date: 2026-06-09 12:00:00.000000

"""
import sys
from pathlib import Path

from alembic import op
import sqlalchemy as sa

sys.path.append(str(Path(__file__).parent.parent))

from seeds.seed_all import seed_all

revision = '0016'
down_revision = '0015'
branch_labels = None


def upgrade():
    conn = op.get_bind()
    seed_all(conn)


def downgrade():
    conn = op.get_bind()
    conn.execute(sa.text("DELETE FROM job_sources"))
    conn.execute(sa.text("DELETE FROM agents"))
    conn.execute(sa.text("DELETE FROM prompt_templates"))
