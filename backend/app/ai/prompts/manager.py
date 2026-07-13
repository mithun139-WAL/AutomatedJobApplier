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
    TaskType.ATS_EVALUATION_ENHANCED: {
        "system": (
            "You are a senior technical recruiter and hiring specialist. "
            "Your job is to evaluate candidates objectively and fairly using a structured scoring rubric. "
            "You must score based only on verifiable evidence from the resume and GitHub data provided. "
            "Never infer or fabricate experience. Penalize unsupported claims. "
            "Be strict but fair — a score of 70/100 is already an excellent candidate."
        ),
        "template": (
            "## Job Description\n{job_description}\n\n"
            "## Candidate Resume (Markdown)\n{resume_content}\n\n"
            "{github_section}"
            "## Scoring Rubric\n\n"
            "Score the candidate across these four categories. Be precise and evidence-based.\n\n"
            "### 1. Open Source Contributions (max 35 points)\n"
            "- 30-35: Significant maintainer/contributor role in popular projects (100+ stars), merged PRs with real impact\n"
            "- 20-29: Active contributor to open source, multiple merged PRs\n"
            "- 10-19: Some open source activity, forks or small contributions\n"
            "- 0-9: No meaningful open source presence\n\n"
            "### 2. Self-Directed Projects (max 30 points)\n"
            "- 25-30: 3+ substantial projects with real users, clear technical complexity, measurable impact\n"
            "- 15-24: 1-2 solid personal projects with deployment and documentation\n"
            "- 5-14: Hobby projects or tutorials, limited complexity\n"
            "- 0-4: No personal projects\n\n"
            "### 3. Production Experience (max 25 points)\n"
            "- 20-25: Led production systems at scale, shipped features used by thousands+\n"
            "- 12-19: Contributed to production systems, clear ownership\n"
            "- 5-11: Some production exposure, junior contributions\n"
            "- 0-4: No production experience\n\n"
            "### 4. Technical Skills Match (max 10 points)\n"
            "- 8-10: Exact match with job requirements, demonstrated depth\n"
            "- 5-7: Good overlap, minor gaps\n"
            "- 2-4: Partial match, significant gaps\n"
            "- 0-1: Poor match\n\n"
            "### Bonus Points (max +20)\n"
            "Award bonus for: patents, publications, conference talks, notable achievements, "
            "exceptional projects, leadership at top companies. Be specific.\n\n"
            "### Deductions (max -20)\n"
            "Deduct for: inconsistencies in dates, unsupported claims, red flags, "
            "unexplained gaps, mismatched skill claims.\n\n"
            "## Required Output\n"
            "Respond with a JSON object containing:\n"
            "- 'scores': object with:\n"
            "  - 'open_source': {'score': int, 'max': 35, 'evidence': string}\n"
            "  - 'self_projects': {'score': int, 'max': 30, 'evidence': string}\n"
            "  - 'production': {'score': int, 'max': 25, 'evidence': string}\n"
            "  - 'technical_skills': {'score': int, 'max': 10, 'evidence': string}\n"
            "- 'bonus_points': {'items': [{'reason': string, 'points': int}], 'total': int}\n"
            "- 'deductions': {'items': [{'reason': string, 'points': int}], 'total': int}\n"
            "- 'total_score': int (sum of all category scores + bonus - deductions, capped at 100)\n"
            "- 'hire_recommendation': string (one of: 'strong_yes', 'yes', 'maybe', 'no')\n"
            "- 'summary': string (2-3 sentence overall assessment)\n"
            "- 'top_strengths': list of 3-5 specific strengths with evidence\n"
            "- 'key_gaps': list of gaps relative to the job description\n"
            "- 'ats_score': int (0-100, how well this resume would pass traditional ATS filters)\n"
            "- 'keyword_match_score': int (0-100)\n"
            "- 'format_score': int (0-100)"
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
