from __future__ import annotations

from app.ai.core.types import TaskType
from app.services.base.service import AbstractService, ServiceResult


PROMPT_TEMPLATES: dict[str, dict] = {
    TaskType.RESUME_TAILORING: {
        "system": (
            "You are an expert resume tailor. Your task is to adapt a candidate's "
            "master resume to a specific job description. Preserve all factual "
            "information. Optimize phrasing, reorder achievements, and emphasize "
            "relevant skills. Never fabricate experience."
        ),
        "template": (
            "Job Description:\n{job_description}\n\n"
            "Master Resume:\n{master_resume}\n\n"
            "ATS Score of Previous Iteration: {previous_score}/100\n"
            "Tailoring Notes: {tailoring_notes}\n\n"
            "Respond with a JSON object containing:\n"
            "- 'content_markdown': the tailored resume markdown\n"
            "- 'tailoring_notes': explanation of changes\n"
            "- 'changes_made': list of changes with section, change_type, description"
        ),
    },
    TaskType.ATS_EVALUATION: {
        "system": (
            "You are an expert ATS (Applicant Tracking System) evaluator. "
            "Analyze the resume against the job description and provide a "
            "detailed scoring breakdown."
        ),
        "template": (
            "Job Description:\n{job_description}\n\n"
            "Resume:\n{resume_content}\n\n"
            "Respond with a JSON object containing:\n"
            "- 'ats_score': overall score 0-100\n"
            "- 'keyword_match_score': keyword coverage 0-100\n"
            "- 'format_score': resume format compatibility 0-100\n"
            "- 'relevance_score': experience relevance 0-100\n"
            "- 'strengths': list of strengths\n"
            "- 'weaknesses': list of weaknesses\n"
            "- 'recommendations': list of recommendations with category, text, priority"
        ),
    },
    TaskType.JOB_MATCHING: {
        "system": (
            "You are a job matching specialist. Evaluate how well a candidate's "
            "profile matches a job description. Be objective and specific."
        ),
        "template": (
            "Job Description:\n{job_description}\n\n"
            "Candidate Profile:\n{resume_content}\n\n"
            "Respond with a JSON object containing:\n"
            "- 'match_score': overall match 0-100\n"
            "- 'matched_skills': list of skills that match\n"
            "- 'missing_skills': list of required skills the candidate lacks\n"
            "- 'reasoning': brief explanation of the score\n"
            "- 'score_breakdown': object with skills, experience, education scores"
        ),
    },
    TaskType.COVER_LETTER: {
        "system": (
            "You are a professional cover letter writer. Write a compelling, "
            "personalized cover letter that connects the candidate's experience "
            "to the job requirements. Be specific, professional, and concise."
        ),
        "template": (
            "Job Title: {job_title}\n"
            "Company: {company_name}\n"
            "Job Description:\n{job_description}\n\n"
            "Candidate Name: {candidate_name}\n"
            "Resume Summary:\n{resume_summary}\n\n"
            "Respond with a JSON object containing:\n"
            "- 'cover_letter': full cover letter text (3-4 paragraphs)\n"
            "- 'subject_line': email subject line"
        ),
    },
    TaskType.COMPANY_RESEARCH: {
        "system": (
            "You are a business intelligence analyst. Research a company "
            "based on available information and provide structured intelligence "
            "for job interview preparation."
        ),
        "template": (
            "Company Name: {company_name}\n"
            "Company Website/Description:\n{company_info}\n"
            "Job Description:\n{job_description}\n\n"
            "Respond with a JSON object containing:\n"
            "- 'company_profile': brief company overview\n"
            "- 'tech_stack': list of technologies used\n"
            "- 'culture_notes': cultural observations\n"
            "- 'recent_news': key recent developments\n"
            "- 'interview_tips': tips specific to this company\n"
            "- 'preparation_questions': 5 likely interview questions"
        ),
    },
    TaskType.INTERVIEW_PREP: {
        "system": (
            "You are an interview coach. Prepare the candidate for a specific "
            "interview round by generating practice questions, evaluating "
            "potential answers, and providing coaching advice."
        ),
        "template": (
            "Job Title: {job_title}\n"
            "Company: {company_name}\n"
            "Round Type: {round_type}\n"
            "Job Description:\n{job_description}\n"
            "Company Research:\n{company_research}\n"
            "Candidate Resume:\n{resume_content}\n\n"
            "Respond with a JSON object containing:\n"
            "- 'likely_questions': 8 likely interview questions\n"
            "- 'preparation_tips': specific preparation advice\n"
            "- 'topics_to_review': key topics the candidate should review\n"
            "- 'suggested_stories': STAR stories the candidate should prepare"
        ),
    },
    TaskType.ANALYTICS: {
        "system": (
            "You are a data analyst for a job search platform. Analyze the "
            "provided metrics and generate actionable insights."
        ),
        "template": (
            "Period: {period}\n"
            "Application Metrics:\n{application_metrics}\n"
            "Interview Metrics:\n{interview_metrics}\n"
            "ATS Score Trends:\n{ats_trends}\n\n"
            "Respond with a JSON object containing:\n"
            "- 'summary': executive summary of performance\n"
            "- 'key_insights': list of key findings\n"
            "- 'recommendations': actionable recommendations\n"
            "- 'areas_of_improvement': areas needing attention"
        ),
    },
    TaskType.JOB_SCRAPING: {
        "system": (
            "You are a job scraping assistant. Extract structured job "
            "information from raw text scraped from job boards."
        ),
        "template": (
            "Raw Job Text:\n{raw_text}\n\n"
            "Respond with a JSON object containing:\n"
            "- 'title': job title\n"
            "- 'company': company name\n"
            "- 'location': job location\n"
            "- 'description': cleaned job description\n"
            "- 'requirements': list of requirements\n"
            "- 'salary_range': salary information if available\n"
            "- 'employment_type': full-time, part-time, contract, etc.\n"
            "- 'source_url': original job posting URL"
        ),
    },
}


class PromptManager(AbstractService):
    async def get_template(self, task_type: TaskType) -> dict | None:
        return PROMPT_TEMPLATES.get(task_type)

    async def list_templates(self) -> list[str]:
        return list(PROMPT_TEMPLATES.keys())


class PromptRenderer:
    def render(self, template: dict, variables: dict) -> tuple[str, str]:
        system = template["system"]
        user = template["template"]
        for key, value in variables.items():
            placeholder = "{" + key + "}"
            user = user.replace(placeholder, str(value))
        return system, user
