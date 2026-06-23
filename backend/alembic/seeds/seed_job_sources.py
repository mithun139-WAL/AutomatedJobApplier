"""Seed data for job_sources reference table.

Safe to re-run: uses INSERT ... ON CONFLICT (name) DO UPDATE.
"""

import uuid
from typing import Any

import sqlalchemy as sa

JOB_SOURCES: list[dict[str, Any]] = [
    {
        "name": "greenhouse",
        "display_name": "Greenhouse",
        "base_url": "https://boards.greenhouse.io",
        "scraper_type": "api",
        "rate_limit": 5,
    },
    {
        "name": "lever",
        "display_name": "Lever",
        "base_url": "https://api.lever.co",
        "scraper_type": "api",
        "rate_limit": 5,
    },
    {
        "name": "wellfound",
        "display_name": "Wellfound (AngelList)",
        "base_url": "https://wellfound.com",
        "scraper_type": "html",
        "rate_limit": 2,
    },
    {
        "name": "remoteok",
        "display_name": "RemoteOK",
        "base_url": "https://remoteok.com",
        "scraper_type": "api",
        "rate_limit": 3,
    },
    {
        "name": "weworkremotely",
        "display_name": "We Work Remotely",
        "base_url": "https://weworkremotely.com",
        "scraper_type": "html",
        "rate_limit": 2,
    },
    {
        "name": "ycombinator",
        "display_name": "YC Jobs",
        "base_url": "https://www.ycombinator.com/jobs",
        "scraper_type": "html",
        "rate_limit": 2,
    },
    {
        "name": "linkedin",
        "display_name": "LinkedIn",
        "base_url": "https://www.linkedin.com/jobs",
        "scraper_type": "html",
        "rate_limit": 1,
        "is_active": False,
    },
    {
        "name": "indeed",
        "display_name": "Indeed",
        "base_url": "https://www.indeed.com",
        "scraper_type": "html",
        "rate_limit": 1,
        "is_active": False,
    },
    {
        "name": "naukri",
        "display_name": "Naukri",
        "base_url": "https://www.naukri.com",
        "scraper_type": "html",
        "rate_limit": 1,
        "is_active": False,
    },
    {
        "name": "manual",
        "display_name": "Manual Entry",
        "base_url": None,
        "scraper_type": "manual",
        "rate_limit": None,
    },
]


def seed(connection: sa.Connection) -> None:
    """Upsert all job sources. Safe to run multiple times."""
    for source in JOB_SOURCES:
        connection.execute(
            sa.text("""
                INSERT INTO job_sources (id, name, display_name, base_url, scraper_type, rate_limit, is_active)
                VALUES (:id, :name, :display_name, :base_url, :scraper_type, :rate_limit, :is_active)
                ON CONFLICT (name) DO UPDATE SET
                    display_name = EXCLUDED.display_name,
                    base_url = EXCLUDED.base_url,
                    scraper_type = EXCLUDED.scraper_type,
                    rate_limit = EXCLUDED.rate_limit,
                    is_active = EXCLUDED.is_active
            """),
            {
                "id": uuid.uuid4(),
                "name": source["name"],
                "display_name": source["display_name"],
                "base_url": source.get("base_url"),
                "scraper_type": source["scraper_type"],
                "rate_limit": source.get("rate_limit"),
                "is_active": source.get("is_active", True),
            },
        )
