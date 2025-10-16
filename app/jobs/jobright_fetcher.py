"""Jobright job listings fetcher using Playwright."""
from datetime import datetime
from typing import List
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from app.jobs.base import BaseFetcher, JobListing
from app.core.logging import get_logger

logger = get_logger(__name__)


class JobrightFetcher(BaseFetcher):
    """Fetch jobs from Jobright.ai using Playwright for JavaScript rendering."""
    
    BASE_URL = "https://jobright.ai"
    
    @property
    def source_name(self) -> str:
        return "jobright"
    
    async def fetch_listings(self) -> List[JobListing]:
        """Fetch job listings from Jobright.ai."""
        logger.info("Fetching jobs from Jobright.ai with Playwright")
        
        jobs = []
        
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                )
                page = await context.new_page()
                
                # Navigate to jobs page
                url = f"{self.BASE_URL}/jobs/recommend?pos=10"
                logger.info(f"Loading Jobright page: {url}")
                await page.goto(url, wait_until="networkidle", timeout=30000)
                
                # Wait a bit for dynamic content
                await page.wait_for_timeout(3000)
                
                # Try multiple selectors for job cards
                selectors = [
                    '[data-testid*="job"]',
                    '[class*="JobCard"]',
                    '[class*="job-card"]',
                    '[class*="job-item"]',
                    'a[href*="/job/"]',
                ]
                
                job_cards = []
                for selector in selectors:
                    job_cards = await page.query_selector_all(selector)
                    if job_cards:
                        logger.info(f"Found {len(job_cards)} jobs with selector: {selector}")
                        break
                
                if not job_cards:
                    logger.warning("No job cards found on Jobright")
                    await browser.close()
                    return []
                
                for card in job_cards[:20]:  # Limit to 20
                    try:
                        # Extract text content
                        text_content = await card.inner_text()
                        
                        # Try to find title (usually in h2, h3, or strong)
                        title_elem = await card.query_selector('h2, h3, strong, [class*="title"]')
                        title = await title_elem.inner_text() if title_elem else text_content.split('\n')[0]
                        
                        # Try to find company
                        company_elem = await card.query_selector('[class*="company"], [class*="Company"]')
                        company = await company_elem.inner_text() if company_elem else "Unknown"
                        
                        # Try to find location
                        location_elem = await card.query_selector('[class*="location"], [class*="Location"]')
                        location = await location_elem.inner_text() if location_elem else "Remote"
                        
                        # Get job URL
                        link_elem = card if await card.get_attribute('href') else await card.query_selector('a')
                        job_url = await link_elem.get_attribute('href') if link_elem else ""
                        
                        if job_url and not job_url.startswith('http'):
                            job_url = f"{self.BASE_URL}{job_url}"
                        
                        if not title or len(title.strip()) < 5:
                            continue
                        
                        job = JobListing(
                            title=title.strip(),
                            company=company.strip(),
                            location=location.strip(),
                            url=job_url if job_url else url,
                            apply_url=job_url if job_url else url,
                            posted_at=datetime.now(),
                            source=self.source_name,
                        )
                        
                        jobs.append(job)
                        
                    except Exception as e:
                        logger.error("Failed to parse Jobright job card", error=str(e))
                        continue
                
                await browser.close()
                
        except Exception as e:
            logger.error("Failed to fetch from Jobright", error=str(e))
            return []
        
        logger.info(f"Fetched {len(jobs)} jobs from Jobright")
        return jobs
