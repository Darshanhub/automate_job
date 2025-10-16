"""Job fetching orchestrator."""
from typing import Optional, List
from sqlmodel import Session, select
from app.jobs.base import JobListing
from app.jobs.linkedin_fetcher import LinkedInFetcher  # Actually RemoteOK
from app.jobs.jobright_fetcher import JobrightFetcher
from app.db.models import Job
from app.core.utils import compute_job_hash
from app.core.logging import get_logger

logger = get_logger(__name__)


class JobOrchestrator:
    """Orchestrates job fetching from multiple sources."""
    
    def __init__(self):
        self.fetchers = [
            LinkedInFetcher(),  # RemoteOK API
            JobrightFetcher(),  # Jobright with Playwright
        ]
    
    async def fetch_all(self, session: Session) -> list[Job]:
        """Fetch jobs from all sources and save new ones to database."""
        new_jobs = []
        
        for fetcher in self.fetchers:
            try:
                logger.info("Fetching from source", source=fetcher.source_name)
                listings = await fetcher.fetch_listings()
                
                for listing in listings:
                    job = await self._process_listing(session, listing)
                    if job:
                        new_jobs.append(job)
                
                logger.info(
                    "Processed listings",
                    source=fetcher.source_name,
                    total=len(listings),
                    new=len([j for j in new_jobs if j.source == fetcher.source_name]),
                )
            except Exception as e:
                logger.error(
                    "Failed to fetch from source",
                    source=fetcher.source_name,
                    error=str(e),
                )
        
        return new_jobs
    
    async def _process_listing(self, session: Session, listing: JobListing) -> Optional[Job]:
        """Process a single listing - deduplicate and save if new."""
        job_hash = compute_job_hash(
            listing.title,
            listing.company,
            listing.location,
            listing.url,
        )
        
        # Check if job already exists
        statement = select(Job).where(Job.hash == job_hash)
        existing_job = session.exec(statement).first()
        
        if existing_job:
            logger.debug("Job already exists", hash=job_hash, title=listing.title)
            return None
        
        # Create new job
        job = Job(
            source=listing.source,
            title=listing.title,
            company=listing.company,
            location=listing.location,
            url=listing.url,
            apply_url=listing.apply_url,
            posted_at=listing.posted_at,
            hash=job_hash,
            status="new",
        )
        
        session.add(job)
        session.commit()
        session.refresh(job)
        
        logger.info(
            "Created new job",
            job_id=str(job.id),
            title=job.title,
            company=job.company,
        )
        
        return job
