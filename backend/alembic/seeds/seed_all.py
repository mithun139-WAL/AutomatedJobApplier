"""Orchestrator: run all seed scripts in dependency order.

Usage:
    from seeds.seed_all import seed_all

    def upgrade():
        conn = op.get_bind()
        seed_all(conn)
"""

import sqlalchemy as sa

from seeds.seed_job_sources import seed as seed_job_sources
from seeds.seed_agents import seed as seed_agents
from seeds.seed_prompt_templates import seed as seed_prompt_templates


def seed_all(connection: sa.Connection) -> None:
    """Run all seeds in dependency order."""
    seed_job_sources(connection)
    seed_agents(connection)
    seed_prompt_templates(connection)
