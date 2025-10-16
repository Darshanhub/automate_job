"""Intern List fetcher."""
from datetime import datetime, timedelta
from typing import Optional
import httpx
from selectolax.parser import HTMLParser
from app.jobs.base import BaseFetcher, JobListing
from app.jobs.rate_limiter import rate_limiter
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class InternListFetcher(BaseFetcher):
    """Fetcher for Intern List postings."""
    
    def __init__(self):
        # Update this to the actual Intern List URL
        self.base_url = "https://www.intern.supply"  # Example - update as needed
        self.headers = {
            "User-Agent": settings.USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }
    
    @property
    def source_name(self) -> str:
        return "intern_list"
    
    async def fetch_listings(self) -> list[JobListing]:
        """Fetch internship listings."""
        listings = []
        
        # Update URL to actual intern list page
        url = f"{self.base_url}/"
        
        try:
            await rate_limiter.acquire()
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=self.headers, follow_redirects=True)
                response.raise_for_status()
                
                listings = self._parse_page(response.text)
                logger.info("Fetched Intern List page", url=url, count=len(listings))
        except Exception as e:
            logger.error("Failed to fetch Intern List", url=url, error=str(e))
        
        return listings
    
    def _parse_page(self, html: str) -> list[JobListing]:
        """Parse intern listings from HTML."""
        listings = []
        tree = HTMLParser(html)
        
        # NOTE: Update selectors based on actual page structure
        rows = tree.css("tr.internship-row, div.internship-item, li.job-listing")
        
        for row in rows:
            try:
                listing = self._parse_row(row)
                if listing:
                    listings.append(listing)
            except Exception as e:
                logger.warning("Failed to parse intern listing", error=str(e))
        
        return listings
    
    def _parse_row(self, row) -> Optional[JobListing]:
        """Parse individual internship row."""
        # Company
        company_elem = row.css_first("td.company, span.company, a.company-link")
        if not company_elem:
            return None
        company = company_elem.text(strip=True)
        
        # Title/Role
        title_elem = row.css_first("td.role, span.position, a.job-title")
        if not title_elem:
            return None
        title = title_elem.text(strip=True)
        
        # Location
        location_elem = row.css_first("td.location, span.location")
        location = location_elem.text(strip=True) if location_elem else "Not specified"
        
        # Application link
        link_elem = row.css_first("a[href*='apply'], a.apply-link, td.link a")
        if not link_elem:
            return None
        
        apply_url = link_elem.attributes.get("href", "")
        if not apply_url:
            return None
        
        # If relative URL, make absolute
        if apply_url.startswith("/"):
            apply_url = f"{self.base_url}{apply_url}"
        
        # Posted date - often not available on intern lists
        posted_at = datetime.utcnow()
        
        return JobListing(
            title=title,
            company=company,
            location=location,
            url=apply_url,  # Often goes directly to application
            apply_url=apply_url,
            posted_at=posted_at,
            source=self.source_name,
        )
