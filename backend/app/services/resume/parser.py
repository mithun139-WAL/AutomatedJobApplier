from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Optional


# ---------------------------------------------------------------------------
# Parsed Data Structures
# ---------------------------------------------------------------------------

@dataclass
class ParsedExperience:
    company_name: str
    role_title: str
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool = False
    description: str | None = None
    achievements: list[str] = field(default_factory=list)
    technologies: list[str] = field(default_factory=list)
    sort_order: int = 0


@dataclass
class ParsedEducation:
    institution_name: str
    degree: str | None = None
    field_of_study: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    achievements: list[str] = field(default_factory=list)
    sort_order: int = 0


@dataclass
class ParsedProject:
    project_name: str
    description: str = ""
    technologies: list[str] = field(default_factory=list)
    project_url: str | None = None
    highlights: list[str] = field(default_factory=list)
    sort_order: int = 0


@dataclass
class ParsedResume:
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    linkedin_url: str | None = None
    github_url: str | None = None
    summary: str | None = None
    skills: list[str] = field(default_factory=list)
    experience: list[ParsedExperience] = field(default_factory=list)
    education: list[ParsedEducation] = field(default_factory=list)
    projects: list[ParsedProject] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Regex Patterns
# ---------------------------------------------------------------------------

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", re.IGNORECASE)
PHONE_RE = re.compile(
    r"(?:\+?1[\s\-.]?)?"
    r"(?:\(?\d{3}\)?[\s\-.]?)"
    r"\d{3}[\s\-.]?\d{4}"
)
LINKEDIN_RE = re.compile(r"linkedin\.com/in/[\w\-]+", re.IGNORECASE)
GITHUB_RE = re.compile(r"github\.com/[\w\-]+", re.IGNORECASE)
URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)

# Date patterns: "Jan 2020", "January 2020", "2020", "01/2020"
MONTH_NAMES = (
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
)
DATE_RE = re.compile(
    rf"({MONTH_NAMES}\.?\s+\d{{4}}|\d{{1,2}}/\d{{4}}|\d{{4}})",
    re.IGNORECASE,
)
DATE_RANGE_RE = re.compile(
    rf"({MONTH_NAMES}\.?\s+\d{{4}}|\d{{1,2}}/\d{{4}}|\d{{4}})"
    rf"\s*[\-–—]+\s*"
    rf"({MONTH_NAMES}\.?\s+\d{{4}}|\d{{1,2}}/\d{{4}}|\d{{4}}|present|current|now)",
    re.IGNORECASE,
)

# Section header detection — order matters (more specific first)
SECTION_PATTERNS = {
    "summary": re.compile(
        r"^(?:professional\s+)?(?:summary|profile|objective|about\s+me|overview)\s*:?\s*$",
        re.IGNORECASE | re.MULTILINE,
    ),
    "experience": re.compile(
        r"^(?:(?:work|professional|relevant|employment)\s+)?experience\s*:?\s*$|"
        r"^(?:work\s+)?history\s*:?\s*$",
        re.IGNORECASE | re.MULTILINE,
    ),
    "education": re.compile(
        r"^education(?:al\s+background)?\s*:?\s*$|"
        r"^academic\s+(?:background|qualifications?)\s*:?\s*$",
        re.IGNORECASE | re.MULTILINE,
    ),
    "skills": re.compile(
        r"^(?:technical\s+)?skills\s*:?\s*$|"
        r"^(?:core\s+)?competenc(?:ies|y)\s*:?\s*$|"
        r"^technologies\s*:?\s*$|"
        r"^tools\s+(?:&\s+technologies|and\s+technologies)\s*:?\s*$",
        re.IGNORECASE | re.MULTILINE,
    ),
    "projects": re.compile(
        r"^(?:personal\s+|notable\s+|key\s+)?projects?\s*:?\s*$|"
        r"^side\s+projects?\s*:?\s*$",
        re.IGNORECASE | re.MULTILINE,
    ),
    "certifications": re.compile(
        r"^certifications?\s*:?\s*$|"
        r"^licenses?\s+(?:&\s+certifications?)?\s*:?\s*$",
        re.IGNORECASE | re.MULTILINE,
    ),
}

# Degree keywords for education parsing
DEGREE_PATTERNS = re.compile(
    r"(?:Bachelor(?:'s)?|Master(?:'s)?|Doctor(?:ate)?|Ph\.?D\.?|B\.?S\.?|"
    r"B\.?A\.?|M\.?S\.?|M\.?A\.?|M\.?B\.?A\.?|B\.?E\.?|B\.?Tech\.?|"
    r"M\.?Tech\.?|Associate(?:'s)?|Diploma)",
    re.IGNORECASE,
)

MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _parse_date(raw: str) -> date | None:
    """Parse a date string like 'Jan 2020', '01/2020', '2020' into a date."""
    raw = raw.strip().rstrip(".")
    # "Month Year"
    m = re.match(rf"({MONTH_NAMES})\.?\s+(\d{{4}})", raw, re.IGNORECASE)
    if m:
        month_str = m.group(1).lower()[:3]
        month = MONTH_MAP.get(month_str, 1)
        year = int(m.group(2))
        return date(year, month, 1)
    # "MM/YYYY"
    m = re.match(r"(\d{1,2})/(\d{4})", raw)
    if m:
        return date(int(m.group(2)), int(m.group(1)), 1)
    # Just year
    m = re.match(r"^(\d{4})$", raw)
    if m:
        return date(int(m.group(1)), 1, 1)
    return None


def _extract_date_range(text: str) -> tuple[date | None, date | None, bool]:
    """Extract (start_date, end_date, is_current) from a text block."""
    m = DATE_RANGE_RE.search(text)
    if m:
        start = _parse_date(m.group(1))
        end_raw = m.group(2).strip().lower()
        is_current = end_raw in ("present", "current", "now")
        end = None if is_current else _parse_date(end_raw)
        return start, end, is_current
    # Single date fallback
    m = DATE_RE.search(text)
    if m:
        return _parse_date(m.group(1)), None, False
    return None, None, False


def _split_into_sections(text: str) -> dict[str, str]:
    """
    Split resume text into named sections.
    Returns dict mapping section_name -> section_content.
    """
    lines = text.splitlines()
    sections: dict[str, list[str]] = {"header": []}
    current_section = "header"

    for line in lines:
        stripped = line.strip()
        matched_section = None
        for section_name, pattern in SECTION_PATTERNS.items():
            if pattern.match(stripped):
                matched_section = section_name
                break
        if matched_section:
            current_section = matched_section
            sections.setdefault(current_section, [])
        else:
            sections.setdefault(current_section, []).append(line)

    return {k: "\n".join(v).strip() for k, v in sections.items()}


def _extract_bullet_points(text: str) -> list[str]:
    """Extract bullet points from a text block."""
    bullets = []
    for line in text.splitlines():
        stripped = line.strip()
        # Remove common bullet markers
        cleaned = re.sub(r"^[\•\-\*\·\◦\▪\▸\►\➤\✓\✔\→\–]+\s*", "", stripped)
        if cleaned and len(cleaned) > 5:
            bullets.append(cleaned)
    return bullets


def _extract_skills_from_text(text: str) -> list[str]:
    """Parse skills section into individual skills."""
    skills = []
    # Remove category labels like "Programming Languages:", "Tools:"
    text = re.sub(r"^[A-Za-z\s\&\/]+:\s*", "", text, flags=re.MULTILINE)

    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        # Remove bullet markers
        line = re.sub(r"^[\•\-\*]+\s*", "", line)
        # Split on common delimiters
        parts = re.split(r"[,;|/·]+", line)
        for part in parts:
            skill = part.strip().strip("•-*·")
            if skill and 1 < len(skill) <= 60 and not DATE_RE.match(skill):
                skills.append(skill)
    # Deduplicate preserving order (case-insensitive)
    seen: set[str] = set()
    unique: list[str] = []
    for s in skills:
        if s and s.lower() not in seen:
            seen.add(s.lower())
            unique.append(s)
    return unique


def _parse_experience_blocks(text: str) -> list[ParsedExperience]:
    """
    Parse work experience section into structured entries.
    Heuristic: entries are separated by blank lines or date ranges.
    """
    experiences = []
    if not text:
        return experiences

    # Split on double newlines (paragraph breaks)
    blocks = re.split(r"\n\s*\n", text)
    sort_order = 0

    for block in blocks:
        block = block.strip()
        if not block or len(block) < 10:
            continue

        lines = [l.strip() for l in block.splitlines() if l.strip()]
        if not lines:
            continue

        start_date, end_date, is_current = _extract_date_range(block)

        # Company and title are typically in the first 2 lines
        company_name = lines[0] if lines else "Unknown"
        role_title = lines[1] if len(lines) > 1 else "Unknown"

        # If first line contains a date, skip it for company detection
        if DATE_RE.search(company_name) and len(lines) > 1:
            company_name = lines[1]
            role_title = lines[2] if len(lines) > 2 else "Unknown"

        # Clean out date info from company/role
        company_name = re.sub(r"\|.*$", "", company_name).strip()
        company_name = re.sub(r"\s+[-–—]\s+.*$", "", company_name).strip()

        # Extract bullets from the rest of the block
        remaining_text = "\n".join(lines[2:]) if len(lines) > 2 else ""
        bullets = _extract_bullet_points(remaining_text)

        # Skip blocks that look like just headers with no content
        if len(company_name) < 2 or len(company_name) > 200:
            continue

        exp = ParsedExperience(
            company_name=company_name[:255],
            role_title=role_title[:255],
            start_date=start_date,
            end_date=end_date,
            is_current=is_current,
            description=remaining_text[:2000] if remaining_text else None,
            achievements=bullets[:20],
            sort_order=sort_order,
        )
        experiences.append(exp)
        sort_order += 1

    return experiences[:20]  # Cap at 20 entries


def _parse_education_blocks(text: str) -> list[ParsedEducation]:
    """Parse education section into structured entries."""
    educations = []
    if not text:
        return educations

    blocks = re.split(r"\n\s*\n", text)
    sort_order = 0

    for block in blocks:
        block = block.strip()
        if not block or len(block) < 5:
            continue

        lines = [l.strip() for l in block.splitlines() if l.strip()]
        if not lines:
            continue

        start_date, end_date, _ = _extract_date_range(block)
        institution_name = lines[0][:255] if lines else "Unknown"

        degree = None
        field_of_study = None
        achievements = []

        for line in lines[1:]:
            deg_m = DEGREE_PATTERNS.search(line)
            if deg_m and degree is None:
                degree = line[:255]
                # Try to extract field of study
                fos_m = re.search(r"(?:in|of)\s+(.+)$", line, re.IGNORECASE)
                if fos_m:
                    field_of_study = fos_m.group(1).strip()[:255]
            elif re.match(r"^[\•\-\*]", line):
                achievements.append(line.lstrip("•-* "))

        if len(institution_name) < 2:
            continue

        edu = ParsedEducation(
            institution_name=institution_name,
            degree=degree,
            field_of_study=field_of_study,
            start_date=start_date,
            end_date=end_date,
            achievements=achievements[:10],
            sort_order=sort_order,
        )
        educations.append(edu)
        sort_order += 1

    return educations[:10]


def _parse_project_blocks(text: str) -> list[ParsedProject]:
    """Parse projects section into structured entries."""
    projects = []
    if not text:
        return projects

    blocks = re.split(r"\n\s*\n", text)
    sort_order = 0

    for block in blocks:
        block = block.strip()
        if not block or len(block) < 5:
            continue

        lines = [l.strip() for l in block.splitlines() if l.strip()]
        if not lines:
            continue

        project_name = lines[0][:255]
        # Remove bullet markers from name
        project_name = re.sub(r"^[\•\-\*]+\s*", "", project_name).strip()

        # Find URL if present
        url_m = URL_RE.search(block)
        project_url = url_m.group(0) if url_m else None

        description_lines = lines[1:] if len(lines) > 1 else []
        description = " ".join(description_lines)[:2000]

        # Extract technology mentions (in parens or after "Tech:" label)
        technologies = []
        tech_m = re.search(r"[Tt]ech(?:nologies|nology|:)\s*:?\s*(.+?)(?:\n|$)", block)
        if tech_m:
            technologies = [t.strip() for t in re.split(r"[,;|]", tech_m.group(1)) if t.strip()]

        # Also look for parenthetical tech
        paren_m = re.search(r"\(([^)]+)\)", block)
        if paren_m and not technologies:
            candidates = [t.strip() for t in paren_m.group(1).split(",")]
            # Heuristic: short tokens that look like tech names
            technologies = [c for c in candidates if 1 < len(c) <= 30]

        highlights = _extract_bullet_points("\n".join(description_lines))

        if len(project_name) < 2:
            continue

        proj = ParsedProject(
            project_name=project_name,
            description=description,
            technologies=technologies[:20],
            project_url=project_url,
            highlights=highlights[:10],
            sort_order=sort_order,
        )
        projects.append(proj)
        sort_order += 1

    return projects[:15]


# ---------------------------------------------------------------------------
# Main Parser
# ---------------------------------------------------------------------------

class ResumeParserService:
    """
    Deterministic, regex-based resume parser.

    Converts plain text extracted from a PDF/DOCX into a structured
    ParsedResume object. No LLM calls — zero token cost.

    Designed for robustness over precision. False negatives (missed data)
    are preferred over false positives (wrong data).
    """

    @staticmethod
    def parse(text: str) -> ParsedResume:
        """Parse raw resume text into a structured ParsedResume."""
        result = ParsedResume()
        if not text.strip():
            return result

        # --- Contact info (from full text) ---
        email_m = EMAIL_RE.search(text)
        result.email = email_m.group(0) if email_m else None

        phone_m = PHONE_RE.search(text)
        result.phone = phone_m.group(0).strip() if phone_m else None

        linkedin_m = LINKEDIN_RE.search(text)
        result.linkedin_url = f"https://www.{linkedin_m.group(0)}" if linkedin_m else None

        github_m = GITHUB_RE.search(text)
        result.github_url = f"https://www.{github_m.group(0)}" if github_m else None

        # --- Candidate name: heuristic — first non-empty line, short, no digits ---
        for line in text.splitlines():
            line = line.strip()
            if (
                line
                and not EMAIL_RE.search(line)
                and not PHONE_RE.search(line)
                and not re.search(r"http", line, re.IGNORECASE)
                and len(line.split()) <= 5
                and len(line) >= 3
                and re.match(r"^[A-Za-z]", line)
            ):
                result.name = line[:100]
                break

        # --- Split into sections ---
        sections = _split_into_sections(text)

        # --- Summary ---
        summary_text = sections.get("summary", "")
        if summary_text:
            # Take first 500 chars as summary
            result.summary = " ".join(summary_text.split())[:500]

        # --- Skills ---
        skills_text = sections.get("skills", "")
        if skills_text:
            result.skills = _extract_skills_from_text(skills_text)

        # --- Experience ---
        exp_text = sections.get("experience", "")
        if exp_text:
            result.experience = _parse_experience_blocks(exp_text)

        # --- Education ---
        edu_text = sections.get("education", "")
        if edu_text:
            result.education = _parse_education_blocks(edu_text)

        # --- Projects ---
        proj_text = sections.get("projects", "")
        if proj_text:
            result.projects = _parse_project_blocks(proj_text)

        return result

    @staticmethod
    def to_content_json(parsed: ParsedResume) -> dict:
        """Serialize ParsedResume to a JSON-serializable dict for storage."""
        def _date_str(d: date | None) -> str | None:
            return d.isoformat() if d else None

        return {
            "contact": {
                "name": parsed.name,
                "email": parsed.email,
                "phone": parsed.phone,
                "linkedin_url": parsed.linkedin_url,
                "github_url": parsed.github_url,
            },
            "summary": parsed.summary,
            "skills": parsed.skills,
            "experience": [
                {
                    "company_name": e.company_name,
                    "role_title": e.role_title,
                    "start_date": _date_str(e.start_date),
                    "end_date": _date_str(e.end_date),
                    "is_current": e.is_current,
                    "description": e.description,
                    "achievements": e.achievements,
                    "technologies": e.technologies,
                }
                for e in parsed.experience
            ],
            "education": [
                {
                    "institution_name": e.institution_name,
                    "degree": e.degree,
                    "field_of_study": e.field_of_study,
                    "start_date": _date_str(e.start_date),
                    "end_date": _date_str(e.end_date),
                    "achievements": e.achievements,
                }
                for e in parsed.education
            ],
            "projects": [
                {
                    "project_name": p.project_name,
                    "description": p.description,
                    "technologies": p.technologies,
                    "project_url": p.project_url,
                    "highlights": p.highlights,
                }
                for p in parsed.projects
            ],
        }
