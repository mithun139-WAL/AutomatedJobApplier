"""Seed data for prompt_templates reference table.

Safe to re-run: uses INSERT ... ON CONFLICT (name) DO UPDATE.
"""

import uuid
from typing import Any

import sqlalchemy as sa

PROMPT_TEMPLATES: list[dict[str, Any]] = [
    {
        "name": "resume_tailoring_v1",
        "description": "Tailor a master resume to match a specific job description",
        "category": "resume_tailoring",
        "template_text": (
            "You are an expert resume writer. Tailor the following resume to match "
            "the job description below.\n\n"
            "JOB DESCRIPTION:\n{job_description}\n\n"
            "MASTER RESUME:\n{resume_content}\n\n"
            "Generate a tailored version that:\n"
            "1. Rewrites bullet points to use keywords from the job description\n"
            "2. Reorders skills to prioritize those mentioned in the JD\n"
            "3. Adjusts the professional summary to align with the role\n"
            "4. Keeps all dates and company names accurate\n"
            "5. Does NOT fabricate experience or skills\n\n"
            "Return the tailored resume in the same format as the master resume."
        ),
        "model_provider": "ollama",
        "model_name": "qwen2.5:32b",
        "version": 1,
    },
    {
        "name": "ats_evaluation_v1",
        "description": "Score a resume against a job description for ATS compatibility",
        "category": "ats_evaluation",
        "template_text": (
            "You are an ATS (Applicant Tracking System) expert. Evaluate how well "
            "the following resume matches the job description.\n\n"
            "JOB DESCRIPTION:\n{job_description}\n\n"
            "RESUME:\n{resume_content}\n\n"
            "Provide:\n"
            "1. Overall ATS score (0-100)\n"
            "2. Keyword match score (0-100)\n"
            "3. Format score (0-100)\n"
            "4. Relevance score (0-100)\n"
            "5. Matched keywords\n"
            "6. Missing keywords\n"
            "7. Strengths\n"
            "8. Weaknesses\n"
            "9. Specific recommendations for improvement\n\n"
            "Return as JSON."
        ),
        "model_provider": "ollama",
        "model_name": "qwen2.5:32b",
        "version": 1,
    },
    {
        "name": "job_matching_v1",
        "description": "Match a user profile against a job posting",
        "category": "job_matching",
        "template_text": (
            "You are a job matching algorithm. Analyze how well the following "
            "candidate profile matches the job posting.\n\n"
            "CANDIDATE PROFILE:\n{user_profile}\n\n"
            "JOB POSTING:\n{job_description}\n\n"
            "Provide:\n"
            "1. Match score (0-100)\n"
            "2. Matching skills\n"
            "3. Missing skills or gaps\n"
            "4. Experience match assessment\n"
            "5. Overall reason for the score\n\n"
            "Return as JSON."
        ),
        "model_provider": "ollama",
        "model_name": "qwen2.5:7b",
        "version": 1,
    },
    {
        "name": "cover_letter_v1",
        "description": "Generate a tailored cover letter",
        "category": "cover_letter",
        "template_text": (
            "You are a professional cover letter writer. Write a compelling cover letter "
            "for the following job application.\n\n"
            "JOB DESCRIPTION:\n{job_description}\n\n"
            "RESUME:\n{resume_content}\n\n"
            "COMPANY NAME: {company_name}\n"
            "YOUR NAME: {user_name}\n\n"
            "Write a professional cover letter that:\n"
            "1. Addresses the hiring manager by inferred title\n"
            "2. Opens with enthusiasm for the role and company\n"
            "3. Highlights 2-3 key achievements relevant to the JD\n"
            "4. Explains why you're a great fit\n"
            "5. Closes with a call to action\n\n"
            "Keep it to 3-4 paragraphs. Be specific, not generic."
        ),
        "model_provider": "ollama",
        "model_name": "qwen2.5:32b",
        "version": 1,
    },
    {
        "name": "interview_prep_v1",
        "description": "Generate interview preparation materials",
        "category": "interview_prep",
        "template_text": (
            "You are an interview coach. Prepare the candidate for their interview "
            "at {company_name} for the {role_title} position.\n\n"
            "JOB DESCRIPTION:\n{job_description}\n\n"
            "RESUME:\n{resume_content}\n\n"
            "Generate:\n"
            "1. Key topics to study\n"
            "2. Expected interview questions with suggested answers\n"
            "3. Behavioral stories (STAR format) from the resume\n"
            "4. Questions the candidate should ask the interviewer\n"
            "5. Technical concepts to review\n\n"
            "Tailor the prep to the specific role and company."
        ),
        "model_provider": "ollama",
        "model_name": "qwen2.5:32b",
        "version": 1,
    },
    {
        "name": "company_research_v1",
        "description": "Research a company for job applications and interviews",
        "category": "company_research",
        "template_text": (
            "You are a business researcher. Research {company_name} for a candidate "
            "preparing for a job application or interview.\n\n"
            "COMPANY: {company_name}\n"
            "WEBSITE: {company_website}\n"
            "INDUSTRY: {industry}\n\n"
            "Provide:\n"
            "1. Company overview and mission\n"
            "2. Key products/services\n"
            "3. Tech stack (if known)\n"
            "4. Company culture\n"
            "5. Recent news and developments\n"
            "6. Typical interview process\n"
            "7. Known salary ranges for {role_title}\n\n"
            "Be factual. If unsure about something, say so."
        ),
        "model_provider": "ollama",
        "model_name": "qwen2.5:32b",
        "version": 1,
    },
    {
        "name": "keyword_extraction_v1",
        "description": "Extract key skills and keywords from a job description",
        "category": "other",
        "template_text": (
            "Extract all key skills, technologies, qualifications, and requirements "
            "from the following job description.\n\n"
            "JOB DESCRIPTION:\n{job_description}\n\n"
            "Categorize each keyword as:\n"
            "- required: explicitly required\n"
            "- preferred: nice-to-have\n"
            "- optional: mentioned but not required\n\n"
            "Return as JSON array with: keyword, category, importance."
        ),
        "model_provider": "ollama",
        "model_name": "qwen2.5:7b",
        "version": 1,
    },
]


def seed(connection: sa.Connection) -> None:
    """Upsert all prompt templates. Safe to run multiple times."""
    for template in PROMPT_TEMPLATES:
        connection.execute(
            sa.text("""
                INSERT INTO prompt_templates (id, name, description, category, template_text, model_provider, model_name, version, is_active)
                VALUES (:id, :name, :description, :category, :template_text, :model_provider, :model_name, :version, TRUE)
                ON CONFLICT (name) DO UPDATE SET
                    description = EXCLUDED.description,
                    category = EXCLUDED.category,
                    template_text = EXCLUDED.template_text,
                    model_provider = EXCLUDED.model_provider,
                    model_name = EXCLUDED.model_name,
                    version = EXCLUDED.version
            """),
            {
                "id": uuid.uuid4(),
                "name": template["name"],
                "description": template["description"],
                "category": template["category"],
                "template_text": template["template_text"],
                "model_provider": template["model_provider"],
                "model_name": template["model_name"],
                "version": template["version"],
            },
        )
