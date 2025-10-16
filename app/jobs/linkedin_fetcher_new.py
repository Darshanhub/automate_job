"""LinkedIn job fetcher."""
import asyncio
from typing import List
import httpx
from selectolax.parser import HTMLParser
from app.core.logging import get_logger

logger = get_logger(__name__)


class LinkedInFetcher:
    """Fetch jobs from LinkedIn (public listings)."""
    
    BASE_URL = "https://www.linkedin.com/jobs/search"
    
    async def fetch_internships(self, keywords: str = "software intern", location: str = "United States") -> List[dict]:
        """Fetch internship listings from LinkedIn.
        
        Args:
            keywords: Job search keywords
            location: Location to search
            
        Returns:
            List of job dictionaries
        """
        jobs = []
        
        params = {
            "keywords": keywords,
            "location": location,
            "f_TPR": "r86400",  # Posted in last 24 hours
            "position": "1",
            "pageNum": "0",
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
                
                response = await client.get(self.BASE_URL, params=params, headers=headers)
                response.raise_for_status()
                
                parser = HTMLParser(response.text)
                
                # LinkedIn job cards
                job_cards = parser.css("div.base-card")
                
                for card in job_cards:
                    try:
                        # Extract job details
                        title_elem = card.css_first("h3.base-search-card__title")
                        company_elem = card.css_first("h4.base-search-card__subtitle")
                        location_elem = card.css_first("span.job-search-card__location")
                        link_elem = card.css_first("a.base-card__full-link")
                        
                        if not (title_elem and company_elem and link_elem):
                            continue
                        
                        title = title_elem.text(strip=True)
                        company = company_elem.text(strip=True)
                        loc = location_elem.text(strip=True) if location_elem else location
                        url = link_elem.attributes.get("href", "")
                        
                        # Clean URL (remove tracking params)
                        if "?" in url:
                            url = url.split("?")[0]
                        
                        jobs.append({
                            "title": title,
                            "company": company,
                            "location": loc,
                            "url": url,
                            "description": "",  # LinkedIn requires clicking through for full description
                            "source": "linkedin",
                        })
                        
                    except Exception as e:
                        logger.warning("Failed to parse LinkedIn job card", error=str(e))
                        continue
                
                logger.info("Fetched LinkedIn jobs", count=len(jobs))
                
        except Exception as e:
            logger.error("Failed to fetch LinkedIn jobs", error=str(e))
        
        return jobs
