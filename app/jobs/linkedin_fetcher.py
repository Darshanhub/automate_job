"""LinkedIn job fetcher - Using RemoteOK API for real jobs."""
import asyncio
from typing import List, Optional
from datetime import datetime
import httpx
from app.jobs.base import BaseFetcher, JobListing
from app.core.logging import get_logger

logger = get_logger(__name__)


class LinkedInFetcher(BaseFetcher):
    """Fetch jobs from RemoteOK API (real-time job listings)."""
    
    BASE_URL = "https://remoteok.com/api"
    
    @property
    def source_name(self) -> str:
        """Return source name."""
        return "remoteok"
    
    async def fetch_listings(self) -> List[JobListing]:
        """Fetch real job listings from RemoteOK API."""
        logger.info("Fetching jobs from RemoteOK API")
        
        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                }
                
                response = await client.get(self.BASE_URL, headers=headers)
                response.raise_for_status()
                
                jobs_data = response.json()
                
                # First item is metadata, skip it
                if jobs_data and isinstance(jobs_data, list) and len(jobs_data) > 1:
                    jobs_data = jobs_data[1:]
                
                jobs = []
                for job_data in jobs_data[:20]:  # Limit to 20 jobs
                    try:
                        # Filter for software engineering/developer roles
                        position = job_data.get('position', '').lower()
                        tags = ' '.join(job_data.get('tags', [])).lower()
                        
                        # Look for relevant keywords
                        relevant_keywords = ['software', 'engineer', 'developer', 'backend', 'frontend', 
                                           'full stack', 'python', 'machine learning', 'ml', 'data']
                        
                        is_relevant = any(keyword in position or keyword in tags 
                                        for keyword in relevant_keywords)
                        
                        if not is_relevant:
                            continue
                        
                        # Parse job data
                        company = job_data.get('company', 'Unknown')
                        location = job_data.get('location', 'Remote')
                        url = job_data.get('url', '')
                        if url and not url.startswith('http'):
                            url = f"https://remoteok.com{url}"
                        
                        # Parse posted date
                        posted_at = None
                        if job_data.get('date'):
                            try:
                                posted_at = datetime.fromisoformat(job_data['date'].replace('Z', '+00:00'))
                            except:
                                posted_at = datetime.now()
                        
                        job = JobListing(
                            title=job_data.get('position', 'Unknown Position'),
                            company=company,
                            location=location if location else 'Remote',
                            url=url if url else f"https://remoteok.com/remote-jobs",
                            apply_url=url if url else f"https://remoteok.com/remote-jobs",
                            posted_at=posted_at or datetime.now(),
                            source=self.source_name,
                        )
                        
                        jobs.append(job)
                        
                    except Exception as e:
                        logger.error("Failed to parse job", error=str(e), job_data=job_data.get('id'))
                        continue
                
                logger.info("Fetched real jobs from RemoteOK", count=len(jobs))
                return jobs
                
        except Exception as e:
            logger.error("Failed to fetch from RemoteOK API", error=str(e))
            # Fallback to empty list instead of crashing
            return []
