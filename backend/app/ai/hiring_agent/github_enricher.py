"""
app/ai/hiring_agent/github_enricher.py

Optional GitHub profile enrichment for the hiring-agent pipeline.
Fetches public GitHub data for a candidate to augment resume evaluation.

Ported/adapted from interviewstreet/hiring-agent/github.py.
Uses httpx (already a dependency via the openai SDK).
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.ai.hiring_agent.models import GitHubProfile, GitHubRepo
from app.config import settings

logger = logging.getLogger("app.ai.hiring_agent.github_enricher")

GITHUB_API_BASE = "https://api.github.com"
DEFAULT_TIMEOUT = 15


class GitHubEnricher:
    """
    Fetches GitHub profile and repository data for a candidate.

    If no GITHUB_TOKEN is configured, the enricher still works but will
    hit the unauthenticated rate limit (60 req/hour).
    """

    def __init__(self, token: str | None = None) -> None:
        self._token = token or settings.GITHUB_TOKEN
        self._headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self._token:
            self._headers["Authorization"] = f"Bearer {self._token}"

    async def enrich(self, username: str) -> GitHubProfile | None:
        """
        Fetch a user's GitHub profile and their top repositories.
        Returns None if the user is not found or on network error.
        """
        if not username:
            return None

        async with httpx.AsyncClient(
            base_url=GITHUB_API_BASE,
            headers=self._headers,
            timeout=DEFAULT_TIMEOUT,
        ) as client:
            profile_data = await self._fetch_profile(client, username)
            if profile_data is None:
                return None

            repos = await self._fetch_top_repos(client, username)
            languages = self._extract_languages(repos)

            return GitHubProfile(
                username=username,
                bio=profile_data.get("bio") or "",
                public_repos=profile_data.get("public_repos", 0),
                followers=profile_data.get("followers", 0),
                following=profile_data.get("following", 0),
                company=profile_data.get("company") or "",
                blog=profile_data.get("blog") or "",
                location=profile_data.get("location") or "",
                top_repos=repos,
                languages=languages,
            )

    async def _fetch_profile(
        self, client: httpx.AsyncClient, username: str
    ) -> dict[str, Any] | None:
        try:
            resp = await client.get(f"/users/{username}")
            if resp.status_code == 404:
                logger.warning("GitHub user not found: %s", username)
                return None
            if resp.status_code == 403:
                logger.warning("GitHub rate limit hit for user: %s", username)
                return None
            resp.raise_for_status()
            return resp.json()
        except httpx.TimeoutException:
            logger.warning("GitHub API timeout for user: %s", username)
            return None
        except httpx.HTTPStatusError as e:
            logger.warning("GitHub API error %s for user: %s", e.response.status_code, username)
            return None
        except Exception as e:
            logger.error("Unexpected error fetching GitHub profile: %s", e)
            return None

    async def _fetch_top_repos(
        self, client: httpx.AsyncClient, username: str, per_page: int = 30
    ) -> list[GitHubRepo]:
        try:
            resp = await client.get(
                f"/users/{username}/repos",
                params={"sort": "stars", "direction": "desc", "per_page": per_page},
            )
            if resp.status_code != 200:
                return []
            raw_repos: list[dict] = resp.json()

            repos = []
            for r in raw_repos:
                repos.append(
                    GitHubRepo(
                        name=r.get("name", ""),
                        description=r.get("description") or "",
                        stars=r.get("stargazers_count", 0),
                        forks=r.get("forks_count", 0),
                        language=r.get("language") or "",
                        url=r.get("html_url", ""),
                        is_fork=r.get("fork", False),
                        topics=r.get("topics", []),
                    )
                )
            # Sort by stars desc, original repos first
            repos.sort(key=lambda x: (x.is_fork, -x.stars))
            return repos[:15]

        except Exception as e:
            logger.error("Error fetching repos for %s: %s", username, e)
            return []

    @staticmethod
    def _extract_languages(repos: list[GitHubRepo]) -> list[str]:
        """Get unique languages sorted by frequency across repos."""
        freq: dict[str, int] = {}
        for repo in repos:
            if repo.language:
                freq[repo.language] = freq.get(repo.language, 0) + 1
        return [lang for lang, _ in sorted(freq.items(), key=lambda x: -x[1])]
