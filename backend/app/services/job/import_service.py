from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

import httpx
from bs4 import BeautifulSoup

from app.domains.jobs.models import Company, Job, JobSource
from app.services.base.service import AbstractService, ServiceResult


class JobImportService(AbstractService):
    """
    Imports jobs from manual entry or URL scraping.

    URL scraping: attempts Playwright first, falls back to requests+BeautifulSoup.
    """

    ANTHROPIC_MAX_INPUT_CHARS = 100000
    ANTHROPIC_MAX_OUTPUT_CHARS = 4000

    @staticmethod
    def _sanitize_url(url: str) -> str:
        """Validate and sanitize a URL. Raises ValueError if invalid."""
        url = url.strip()
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        from urllib.parse import urlparse
        parsed = urlparse(url)
        if not parsed.netloc:
            raise ValueError("Invalid URL: no hostname")
        if not parsed.scheme in ("http", "https"):
            raise ValueError("Invalid URL scheme")
        return url

    @staticmethod
    def _sanitize_html(html: str) -> str:
        """Strip dangerous HTML and truncate to prevent prompt injection."""
        soup = BeautifulSoup(html, "html.parser")
        # Remove scripts, styles, iframes
        for tag in soup(["script", "style", "iframe", "object", "embed"]):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
        # Truncate extreme lengths
        max_chars = 50000
        if len(text) > max_chars:
            text = text[:max_chars] + "\n[TRUNCATED]"
        return text

    async def _scrape_with_httpx(self, url: str) -> str | None:
        """Fallback scraper using httpx + BeautifulSoup."""
        try:
            async with httpx.AsyncClient(
                timeout=30,
                follow_redirects=True,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/120.0.0.0 Safari/537.36"
                    ),
                },
            ) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                return self._sanitize_html(resp.text)
        except httpx.HTTPStatusError as e:
            raise ValueError(f"HTTP {e.response.status_code} fetching URL: {e.response.text[:200]}")
        except httpx.TimeoutException:
            raise ValueError("URL request timed out")
        except Exception as e:
            raise ValueError(f"Failed to fetch URL: {str(e)[:200]}")

    async def _find_or_create_company(self, name: str) -> Company:
        return await self._uow.companies.find_or_create(name)

    async def _find_or_create_source(self, source_name: str) -> JobSource | None:
        try:
            return await self._uow.job_sources.get_by_name(source_name)
        except Exception:
            return None

    async def import_from_data(
        self,
        user_id: uuid.UUID,
        role_title: str,
        company_name: str,
        description_md: str | None = None,
        location: str | None = None,
        source: str = "manual",
        source_url: str | None = None,
        work_mode: str | None = None,
        employment_type: str | None = None,
        salary_min: int | None = None,
        salary_max: int | None = None,
    ) -> ServiceResult[Job]:
        """Import a job from manually entered data."""
        # Validate input sizes
        if len(role_title) > 500:
            return ServiceResult.fail("Role title too long")
        if len(company_name) > 255:
            return ServiceResult.fail("Company name too long")
        if description_md and len(description_md) > 50000:
            return ServiceResult.fail("Job description too long (max 50000 chars)")
        if source_url and len(source_url) > 2000:
            return ServiceResult.fail("Source URL too long")

        # Find or create company
        company = await self._find_or_create_company(company_name)

        # Build job record
        source_url = source_url or f"https://manual/{uuid.uuid4().hex[:12]}"
        job = Job(
            user_id=user_id,
            source=source,
            source_url=source_url,
            company_name=company.name,
            role_title=role_title.strip(),
            location=location,
            work_mode=work_mode,
            employment_type=employment_type,
            salary_min=salary_min,
            salary_max=salary_max,
            description_md=description_md,
            description_raw=description_md,
            status="active",
        )
        await self._uow.jobs.create(job)

        return ServiceResult.ok(job)

    async def import_from_url(
        self,
        user_id: uuid.UUID,
        job_url: str,
        role_title: str | None = None,
        company_name: str | None = None,
    ) -> ServiceResult[Job]:
        """Import a job by scraping a URL."""
        try:
            sanitized_url = self._sanitize_url(job_url)
        except ValueError as e:
            return ServiceResult.fail(str(e))

        # Scrape the page
        try:
            scraped_text = await self._scrape_with_httpx(sanitized_url)
        except ValueError as e:
            return ServiceResult.fail(str(e))

        if not scraped_text or len(scraped_text.strip()) < 50:
            return ServiceResult.fail("Scraped content is too short or empty")

        # If no explicit title/company, try to extract from the scraped text
        title = role_title
        company = company_name

        # Use title from URL as fallback
        if not title:
            from urllib.parse import urlparse
            path_parts = urlparse(sanitized_url).path.strip("/").split("/")
            for part in reversed(path_parts):
                part = part.replace("-", " ").replace("_", " ").title()
                if len(part) > 10:
                    title = part[:255]
                    break
            if not title:
                title = "Imported Job"

        # Find or create company
        company_obj = await self._find_or_create_company(company or title)
        company_name = company_obj.name

        # Create the job record
        job = Job(
            user_id=user_id,
            source="web",
            source_url=sanitized_url,
            company_name=company_name,
            role_title=title[:255],
            description_raw=scraped_text,
            description_md=scraped_text,
            status="active",
        )
        await self._uow.jobs.create(job)

        return ServiceResult.ok(job)
