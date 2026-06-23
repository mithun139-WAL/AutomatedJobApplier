"""
Tests for ResumeParserService — deterministic regex parsing.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.services.resume.parser import (
    ResumeParserService,
    _extract_date_range,
    _parse_date,
    _split_into_sections,
    _extract_skills_from_text,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SAMPLE_RESUME = """John Doe
john.doe@example.com | +1 (555) 123-4567
linkedin.com/in/johndoe | github.com/johndoe

Summary
Experienced software engineer with 8+ years building scalable distributed systems.

Experience

Acme Corp
Senior Software Engineer
Jan 2021 - Present
• Led migration of monolith to microservices, reducing latency by 40%
• Built real-time data pipeline processing 1M events/day using Kafka
• Mentored 3 junior engineers; established code review culture

OpenSource Inc
Software Engineer
Mar 2018 - Dec 2020
• Developed REST APIs using FastAPI and PostgreSQL
• Reduced database query time by 60% through indexing and query optimization

Education

State University
Bachelor's in Computer Science
Sep 2014 - May 2018
• GPA: 3.8/4.0
• Dean's List

Skills
Python, FastAPI, PostgreSQL, Redis, Kafka, Docker, Kubernetes, AWS, Git

Projects

JobSearch OS
An AI-powered job application platform built with FastAPI + Next.js
Tech: Python, TypeScript, PostgreSQL, MinIO, Qdrant
• Full-stack development with async Python backend
• Real-time job matching using vector embeddings
"""


# ---------------------------------------------------------------------------
# Date parsing
# ---------------------------------------------------------------------------

class TestDateParsing:

    def test_parse_month_year(self):
        result = _parse_date("Jan 2020")
        assert result == date(2020, 1, 1)

    def test_parse_full_month(self):
        result = _parse_date("January 2020")
        assert result == date(2020, 1, 1)

    def test_parse_month_abbrev_dot(self):
        result = _parse_date("Dec. 2023")
        assert result == date(2023, 12, 1)

    def test_parse_mm_yyyy(self):
        result = _parse_date("03/2022")
        assert result == date(2022, 3, 1)

    def test_parse_year_only(self):
        result = _parse_date("2020")
        assert result == date(2020, 1, 1)

    def test_parse_invalid(self):
        assert _parse_date("garbage") is None
        assert _parse_date("") is None


class TestDateRange:

    def test_range_with_present(self):
        start, end, is_current = _extract_date_range("Jan 2021 - Present")
        assert start == date(2021, 1, 1)
        assert end is None
        assert is_current is True

    def test_range_with_end_date(self):
        start, end, is_current = _extract_date_range("Mar 2018 - Dec 2020")
        assert start == date(2018, 3, 1)
        assert end == date(2020, 12, 1)
        assert is_current is False

    def test_range_with_dash_variants(self):
        start, end, _ = _extract_date_range("Jan 2020 — Dec 2021")
        assert start == date(2020, 1, 1)
        assert end == date(2021, 12, 1)

    def test_no_date(self):
        start, end, is_current = _extract_date_range("No dates here at all")
        assert start is None
        assert end is None
        assert is_current is False


# ---------------------------------------------------------------------------
# Section splitting
# ---------------------------------------------------------------------------

class TestSectionSplitting:

    def test_identifies_experience_section(self):
        sections = _split_into_sections(SAMPLE_RESUME)
        assert "experience" in sections
        assert "Acme Corp" in sections["experience"]

    def test_identifies_education_section(self):
        sections = _split_into_sections(SAMPLE_RESUME)
        assert "education" in sections
        assert "State University" in sections["education"]

    def test_identifies_skills_section(self):
        sections = _split_into_sections(SAMPLE_RESUME)
        assert "skills" in sections
        assert "Python" in sections["skills"]

    def test_identifies_projects_section(self):
        sections = _split_into_sections(SAMPLE_RESUME)
        assert "projects" in sections
        assert "JobSearch OS" in sections["projects"]

    def test_identifies_summary_section(self):
        sections = _split_into_sections(SAMPLE_RESUME)
        assert "summary" in sections
        assert "software engineer" in sections["summary"].lower()


# ---------------------------------------------------------------------------
# Skills parsing
# ---------------------------------------------------------------------------

class TestSkillsParsing:

    def test_comma_separated(self):
        text = "Python, FastAPI, PostgreSQL, Redis"
        skills = _extract_skills_from_text(text)
        assert "Python" in skills
        assert "FastAPI" in skills
        assert "PostgreSQL" in skills
        assert "Redis" in skills

    def test_strips_category_labels(self):
        text = "Programming Languages: Python, Go, TypeScript\nTools: Docker, Kubernetes"
        skills = _extract_skills_from_text(text)
        assert "Python" in skills
        assert "Docker" in skills
        # Category labels should not be in skills
        assert "Programming Languages" not in skills

    def test_no_duplicate_skills(self):
        text = "Python, Python, FastAPI"
        skills = _extract_skills_from_text(text)
        assert skills.count("Python") == 1

    def test_empty_text(self):
        assert _extract_skills_from_text("") == []


# ---------------------------------------------------------------------------
# Full parser
# ---------------------------------------------------------------------------

class TestResumeParserService:

    def test_extracts_email(self):
        parsed = ResumeParserService.parse(SAMPLE_RESUME)
        assert parsed.email == "john.doe@example.com"

    def test_extracts_phone(self):
        parsed = ResumeParserService.parse(SAMPLE_RESUME)
        assert parsed.phone is not None
        assert "555" in parsed.phone

    def test_extracts_linkedin(self):
        parsed = ResumeParserService.parse(SAMPLE_RESUME)
        assert parsed.linkedin_url is not None
        assert "johndoe" in parsed.linkedin_url

    def test_extracts_github(self):
        parsed = ResumeParserService.parse(SAMPLE_RESUME)
        assert parsed.github_url is not None
        assert "johndoe" in parsed.github_url

    def test_extracts_name(self):
        parsed = ResumeParserService.parse(SAMPLE_RESUME)
        assert parsed.name is not None
        assert "John" in parsed.name or "Doe" in parsed.name

    def test_extracts_skills(self):
        parsed = ResumeParserService.parse(SAMPLE_RESUME)
        assert len(parsed.skills) > 0
        skill_names = [s.lower() for s in parsed.skills]
        assert any("python" in s for s in skill_names)

    def test_extracts_experience(self):
        parsed = ResumeParserService.parse(SAMPLE_RESUME)
        assert len(parsed.experience) >= 1
        companies = [e.company_name for e in parsed.experience]
        assert any("Acme" in c for c in companies)

    def test_experience_has_dates(self):
        parsed = ResumeParserService.parse(SAMPLE_RESUME)
        exp = next((e for e in parsed.experience if "Acme" in e.company_name), None)
        if exp:
            assert exp.start_date is not None or exp.is_current

    def test_extracts_education(self):
        parsed = ResumeParserService.parse(SAMPLE_RESUME)
        assert len(parsed.education) >= 1
        assert any("University" in e.institution_name for e in parsed.education)

    def test_extracts_projects(self):
        parsed = ResumeParserService.parse(SAMPLE_RESUME)
        assert len(parsed.projects) >= 1
        assert any("JobSearch" in p.project_name for p in parsed.projects)

    def test_empty_text_returns_empty(self):
        parsed = ResumeParserService.parse("")
        assert parsed.email is None
        assert parsed.phone is None
        assert parsed.skills == []
        assert parsed.experience == []

    def test_to_content_json_structure(self):
        parsed = ResumeParserService.parse(SAMPLE_RESUME)
        json_data = ResumeParserService.to_content_json(parsed)
        assert "contact" in json_data
        assert "skills" in json_data
        assert "experience" in json_data
        assert "education" in json_data
        assert "projects" in json_data

    def test_content_json_contact_fields(self):
        parsed = ResumeParserService.parse(SAMPLE_RESUME)
        json_data = ResumeParserService.to_content_json(parsed)
        contact = json_data["contact"]
        assert "email" in contact
        assert "phone" in contact
        assert "linkedin_url" in contact

    def test_json_serializable(self):
        import json
        parsed = ResumeParserService.parse(SAMPLE_RESUME)
        json_data = ResumeParserService.to_content_json(parsed)
        # Must not raise
        serialized = json.dumps(json_data)
        assert len(serialized) > 0
