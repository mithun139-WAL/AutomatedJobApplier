"""Seed data for agents reference table.

Safe to re-run: uses INSERT ... ON CONFLICT (name) DO UPDATE.
"""

import uuid
from typing import Any

import sqlalchemy as sa

AGENTS: list[dict[str, Any]] = [
    {
        "name": "resume_tailor",
        "display_name": "Resume Tailor",
        "description": "Tailors a master resume to match a specific job description",
        "category": "resume",
        "version": "1.0.0",
        "default_model": "qwen2.5:32b",
    },
    {
        "name": "ats_evaluator",
        "display_name": "ATS Evaluator",
        "description": "Evaluates a resume's ATS compatibility against a job description",
        "category": "ats",
        "version": "1.0.0",
        "default_model": "qwen2.5:32b",
    },
    {
        "name": "job_matcher",
        "display_name": "Job Matcher",
        "description": "Matches user profiles and resumes against job postings",
        "category": "matching",
        "version": "1.0.0",
        "default_model": "qwen2.5:7b",
    },
    {
        "name": "job_scraper",
        "display_name": "Job Scraper",
        "description": "Discovers and collects job postings from external sources",
        "category": "scraper",
        "version": "1.0.0",
        "default_model": "qwen2.5:7b",
    },
    {
        "name": "interview_researcher",
        "display_name": "Interview Researcher",
        "description": "Generates company research and interview preparation materials",
        "category": "research",
        "version": "1.0.0",
        "default_model": "qwen2.5:32b",
    },
    {
        "name": "analytics_agent",
        "display_name": "Analytics Agent",
        "description": "Aggregates job search metrics and generates insights",
        "category": "analytics",
        "version": "1.0.0",
        "default_model": "qwen2.5:7b",
    },
    {
        "name": "cover_letter_generator",
        "display_name": "Cover Letter Generator",
        "description": "Generates tailored cover letters for job applications",
        "category": "resume",
        "version": "1.0.0",
        "default_model": "qwen2.5:32b",
    },
]


def seed(connection: sa.Connection) -> None:
    """Upsert all agents. Safe to run multiple times."""
    for agent in AGENTS:
        connection.execute(
            sa.text("""
                INSERT INTO agents (id, name, display_name, description, category, version, default_model, is_active)
                VALUES (:id, :name, :display_name, :description, :category, :version, :default_model, TRUE)
                ON CONFLICT (name) DO UPDATE SET
                    display_name = EXCLUDED.display_name,
                    description = EXCLUDED.description,
                    category = EXCLUDED.category,
                    version = EXCLUDED.version,
                    default_model = EXCLUDED.default_model
            """),
            {
                "id": uuid.uuid4(),
                "name": agent["name"],
                "display_name": agent["display_name"],
                "description": agent["description"],
                "category": agent["category"],
                "version": agent["version"],
                "default_model": agent["default_model"],
            },
        )
