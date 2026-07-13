import asyncio
import re
import uuid
import structlog
import json
from datetime import datetime
import os

from app.core.uow import UnitOfWork
from app.domains.jobs.models import JobStatus

# MCP imports
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logger = structlog.get_logger(__name__)

# We no longer hardcode keywords here, we derive them dynamically from the user profile

class ScraperService:
    """
    A scraper service that uses jobspy-mcp-server to fetch live job postings.
    """

    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    async def scrape_jobs(self, user_id: uuid.UUID) -> dict:
        """
        Triggered by the UI Reloader. Uses the MCP client to fetch live jobs
        matching role requirements.
        """
        logger.info(f"Starting MCP job scrape for user {user_id}")
        scraped_count = 0
        error_count = 0

        profile = await self.uow.profiles.get_by_user_id(user_id)
        search_term = profile.target_role if profile and profile.target_role else "Software Engineer"
        target_years = profile.years_of_experience if profile and profile.years_of_experience is not None else 0

        # Run UV command pointing to our local jobspy-mcp-server
        # Make sure this path is correctly resolved.
        backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        mcp_dir = os.path.join(backend_dir, "jobspy-mcp-server")

        server_params = StdioServerParameters(
            command="uv",
            args=["run", "--directory", mcp_dir, "jobspy-mcp-server"]
        )

        try:
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    
                    logger.info(f"Calling scrape_jobs_json tool with term: {search_term}")
                    result = await session.call_tool(
                        "scrape_jobs_json",
                        arguments={
                            "search_term": search_term,
                            "site_name": ["indeed", "linkedin"],
                            "results_wanted": 20,
                            "is_remote": True
                        }
                    )
                    
                    if not result.content or len(result.content) == 0:
                        raise ValueError("No content returned from tool")
                        
                    response_text = result.content[0].text
                    
                    try:
                        jobs = json.loads(response_text)
                        if isinstance(jobs, dict) and "error" in jobs:
                            raise ValueError(jobs["error"])
                    except json.JSONDecodeError:
                        logger.error(f"Failed to parse JSON: {response_text[:200]}")
                        raise ValueError("Failed to parse JSON response from MCP server")
                        
                    for job_data in jobs:
                        # job_data contains fields from JobSpy
                        title = job_data.get("title", "")
                        
                        if not self._is_relevant_role(title, search_term):
                            continue
                            
                        # Also check description if available
                        description = job_data.get("description", "")
                        if not self._meets_experience_requirement(title, description, target_years):
                            continue
                            
                        await self._save_job_to_db(user_id, job_data)
                        scraped_count += 1
                        
        except Exception as e:
            logger.error(f"Error during MCP job scrape: {str(e)}")
            error_count += 1
            return {
                "success": False,
                "scraped_count": scraped_count,
                "manual_review_count": 0,
                "errors": error_count,
                "message": f"Error scraping jobs: {str(e)}"
            }

        logger.info(f"Scrape completed. Saved {scraped_count} matching jobs.")
        return {
            "success": True,
            "scraped_count": scraped_count,
            "manual_review_count": 0,
            "errors": error_count,
            "message": f"Successfully scraped {scraped_count} relevant jobs via MCP."
        }

    def _is_relevant_role(self, title: str, search_term: str) -> bool:
        """Filters job titles based on target keywords."""
        if not title:
            return False
        title_lower = title.lower()
        words = [w.lower() for w in search_term.replace(' OR ', ' ').split() if len(w) > 2]
        if not words:
            return True
        return any(word in title_lower for word in words)

    def _meets_experience_requirement(self, title: str, description: str, target_years: int) -> bool:
        """
        Checks if the job's experience requirements roughly match user's experience.
        """
        if not title:
            return False
            
        if target_years == 0:
            return True # Not filtering heavily if user has no years of exp set
            
        title_lower = title.lower()
        desc_lower = description.lower() if description else ""
        
        # 1. If user is experienced, match senior roles explicitly
        if target_years >= 4:
            if any(keyword in title_lower for keyword in ["senior", "staff", "principal", "lead", "sr.", "sr "]):
                return True
            
        # 2. Look for experience strings
        if desc_lower:
            exp_pattern = re.compile(r'([1-9]\d*)\+?\s*years?(\s*of)?\s*experience')
            match = exp_pattern.search(desc_lower)
            if match:
                req_years = int(match.group(1))
                if req_years <= target_years + 2: # Give some leeway
                    return True
                return False
            
        return True

    async def _save_job_to_db(self, user_id: uuid.UUID, job_data: dict):
        """Saves a successfully scraped and filtered job to the database."""
        company_name = job_data.get("company", "Unknown Company")
        if not company_name:
            company_name = "Unknown Company"
            
        company_record = await self.uow.companies.find_or_create(company_name)

        job_payload = {
            "user_id": user_id,
            "source": job_data.get("site", "jobspy"),
            "source_url": job_data.get("job_url", ""),
            "external_id": job_data.get("job_url", ""),
            "company_name": company_record.name,
            "role_title": job_data.get("title", "Unknown Role"),
            "location": job_data.get("location", "Unknown"),
            "description_raw": job_data.get("description", ""),
            "description_md": job_data.get("description", ""), 
            "status": JobStatus.ACTIVE,
            "scraped_at": datetime.utcnow()
        }
        await self.uow.jobs.store_batch([job_payload])
