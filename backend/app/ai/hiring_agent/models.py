"""
app/ai/hiring_agent/models.py

Pydantic models for the hiring-agent evaluation pipeline.
Ported from interviewstreet/hiring-agent/models.py and adapted
to work with the existing AutomatedJobApplier schema.
"""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Category Scores
# ---------------------------------------------------------------------------

class CategoryScore(BaseModel):
    """Score for a single evaluation category."""
    score: int = Field(ge=0, description="Points awarded")
    max: int = Field(description="Maximum possible points")
    evidence: str = Field(default="", description="Evidence from resume/GitHub supporting this score")

    @property
    def percentage(self) -> float:
        if self.max == 0:
            return 0.0
        return round((self.score / self.max) * 100, 1)


class ScoreBreakdown(BaseModel):
    """All four category scores from the hiring-agent rubric."""
    open_source: CategoryScore = Field(
        default_factory=lambda: CategoryScore(score=0, max=35)
    )
    self_projects: CategoryScore = Field(
        default_factory=lambda: CategoryScore(score=0, max=30)
    )
    production: CategoryScore = Field(
        default_factory=lambda: CategoryScore(score=0, max=25)
    )
    technical_skills: CategoryScore = Field(
        default_factory=lambda: CategoryScore(score=0, max=10)
    )

    @property
    def subtotal(self) -> int:
        return (
            self.open_source.score
            + self.self_projects.score
            + self.production.score
            + self.technical_skills.score
        )


class BonusItem(BaseModel):
    reason: str
    points: int = Field(ge=0)


class DeductionItem(BaseModel):
    reason: str
    points: int = Field(ge=0)


class BonusPoints(BaseModel):
    items: list[BonusItem] = Field(default_factory=list)
    total: int = Field(default=0, ge=0, le=20)


class Deductions(BaseModel):
    items: list[DeductionItem] = Field(default_factory=list)
    total: int = Field(default=0, ge=0, le=20)


# ---------------------------------------------------------------------------
# Full Evaluation Result
# ---------------------------------------------------------------------------

class HiringAgentEvaluation(BaseModel):
    """
    Full evaluation result from the hiring-agent pipeline.
    Mirrors the LLM response schema defined in the enhanced ATS prompt.
    """
    scores: ScoreBreakdown = Field(default_factory=ScoreBreakdown)
    bonus_points: BonusPoints = Field(default_factory=BonusPoints)
    deductions: Deductions = Field(default_factory=Deductions)
    total_score: int = Field(default=0, ge=0, le=100)

    hire_recommendation: str = Field(
        default="maybe",
        description="One of: strong_yes, yes, maybe, no",
    )
    summary: str = Field(default="")
    top_strengths: list[str] = Field(default_factory=list)
    key_gaps: list[str] = Field(default_factory=list)

    # Standard ATS metrics (also returned by the enhanced prompt)
    ats_score: int = Field(default=0, ge=0, le=100)
    keyword_match_score: int = Field(default=0, ge=0, le=100)
    format_score: int = Field(default=0, ge=0, le=100)

    @classmethod
    def from_llm_dict(cls, data: dict[str, Any]) -> "HiringAgentEvaluation":
        """
        Parse and validate raw LLM JSON response into this model.
        Handles partial/malformed responses gracefully.
        """
        # Parse scores
        raw_scores = data.get("scores", {})
        scores = ScoreBreakdown(
            open_source=CategoryScore(
                score=int(raw_scores.get("open_source", {}).get("score", 0)),
                max=35,
                evidence=raw_scores.get("open_source", {}).get("evidence", ""),
            ),
            self_projects=CategoryScore(
                score=int(raw_scores.get("self_projects", {}).get("score", 0)),
                max=30,
                evidence=raw_scores.get("self_projects", {}).get("evidence", ""),
            ),
            production=CategoryScore(
                score=int(raw_scores.get("production", {}).get("score", 0)),
                max=25,
                evidence=raw_scores.get("production", {}).get("evidence", ""),
            ),
            technical_skills=CategoryScore(
                score=int(raw_scores.get("technical_skills", {}).get("score", 0)),
                max=10,
                evidence=raw_scores.get("technical_skills", {}).get("evidence", ""),
            ),
        )

        # Parse bonus
        raw_bonus = data.get("bonus_points", {})
        bonus = BonusPoints(
            items=[BonusItem(**i) for i in raw_bonus.get("items", []) if isinstance(i, dict)],
            total=min(int(raw_bonus.get("total", 0)), 20),
        )

        # Parse deductions
        raw_ded = data.get("deductions", {})
        deductions = Deductions(
            items=[DeductionItem(**i) for i in raw_ded.get("items", []) if isinstance(i, dict)],
            total=min(int(raw_ded.get("total", 0)), 20),
        )

        # Compute total score: cap at 100, floor at 0
        raw_total = data.get("total_score", scores.subtotal + bonus.total - deductions.total)
        total = max(0, min(100, int(raw_total)))

        return cls(
            scores=scores,
            bonus_points=bonus,
            deductions=deductions,
            total_score=total,
            hire_recommendation=data.get("hire_recommendation", "maybe"),
            summary=data.get("summary", ""),
            top_strengths=data.get("top_strengths", []),
            key_gaps=data.get("key_gaps", []),
            ats_score=min(100, int(data.get("ats_score", total))),
            keyword_match_score=min(100, int(data.get("keyword_match_score", 0))),
            format_score=min(100, int(data.get("format_score", 0))),
        )

    def to_db_dict(self) -> dict[str, Any]:
        """Serialize to a flat dict for storage in the JSONB column."""
        return self.model_dump()


# ---------------------------------------------------------------------------
# GitHub Enrichment
# ---------------------------------------------------------------------------

class GitHubRepo(BaseModel):
    name: str
    description: str = ""
    stars: int = 0
    forks: int = 0
    language: str = ""
    url: str = ""
    is_fork: bool = False
    topics: list[str] = Field(default_factory=list)


class GitHubProfile(BaseModel):
    username: str
    bio: str = ""
    public_repos: int = 0
    followers: int = 0
    following: int = 0
    company: str = ""
    blog: str = ""
    location: str = ""
    top_repos: list[GitHubRepo] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)

    def to_context_string(self) -> str:
        """Render GitHub data as a text section for the LLM prompt."""
        lines = [
            "## GitHub Profile",
            f"Username: {self.username}",
        ]
        if self.bio:
            lines.append(f"Bio: {self.bio}")
        if self.followers:
            lines.append(f"Followers: {self.followers}")
        if self.languages:
            lines.append(f"Primary Languages: {', '.join(self.languages[:5])}")
        if self.top_repos:
            lines.append("\n### Top Repositories")
            for repo in self.top_repos[:7]:
                star_info = f" ⭐{repo.stars}" if repo.stars else ""
                fork_marker = " [fork]" if repo.is_fork else ""
                desc = f" — {repo.description}" if repo.description else ""
                lines.append(f"- **{repo.name}**{star_info}{fork_marker}{desc}")
                if repo.topics:
                    lines.append(f"  Topics: {', '.join(repo.topics[:5])}")
        lines.append("")
        return "\n".join(lines)
