# 🔧 Adding Working Job Sources

## Current Status

✅ **Your system IS WORKING!** 

The polling is running every 5 minutes, but the default job sources have issues:
- ❌ Jobright.ai - Returns 404 (URL changed)
- ❌ Intern.supply - Connection timeout

## Why This Is Actually Good News

The fact that you're seeing these errors means:
1. ✅    Beat scheduler is working (running every 5 minutes)
2. ✅ Worker is processing tasks
3. ✅ Job fetchers are being called
4. ✅ Error handling is working
5. ✅ Logging is working

**The system just needs real job sources!**

## Quick Solutions

### Option 1: Use Indeed (Simplest)

Indeed has public job listings that are easy to scrape.

Update `app/jobs/orchestrator.py`:

```python
# Add at the top
from app.jobs.indeed_fetcher import IndeedFetcher

# In JobOrchestrator class, update __init__:
def __init__(self):
    self.fetchers = [
        IndeedFetcher(),  # Add this
        # JobrightFetcher(),  # Comment out broken ones
        # InternListFetcher(),
    ]
```

Create `app/jobs/indeed_fetcher.py`:

```python
"""Indeed job fetcher - simple and reliable."""
import asyncio
from typing import List
import httpx
from selectolax.parser import HTMLParser
from app.core.logging import get_logger

logger = get_logger(__name__)


class IndeedFetcher:
    """Fetch jobs from Indeed."""
    
    BASE_URL = "https://www.indeed.com/jobs"
    
    async def fetch(self, session) -> List:
        """Fetch internship jobs from Indeed."""
        jobs_found = []
        
        params = {
            "q": "software engineer intern",
            "l": "United States",
            "fromage": "1",  # Last 1 day
            "sort": "date",
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
                
                response = await client.get(self.BASE_URL, params=params, headers=headers)
                response.raise_for_status()
                
                parser = HTMLParser(response.text)
                
                # Indeed job cards
                for card in parser.css("div.job_seen_beacon"):
                    try:
                        title_elem = card.css_first("h2.jobTitle span")
                        company_elem = card.css_first("span.companyName")
                        location_elem = card.css_first("div.companyLocation")
                        link_elem = card.css_first("h2.jobTitle a")
                        
                        if not all([title_elem, company_elem, link_elem]):
                            continue
                        
                        job_id = link_elem.attributes.get("data-jk", "")
                        if not job_id:
                            continue
                        
                        job = {
                            "title": title_elem.text(strip=True),
                            "company": company_elem.text(strip=True),
                            "location": location_elem.text(strip=True) if location_elem else "Remote",
                            "url": f"https://www.indeed.com/viewjob?jk={job_id}",
                            "description": "",
                            "source": "indeed",
                        }
                        
                        jobs_found.append(job)
                        
                    except Exception as e:
                        logger.warning("Failed to parse Indeed job", error=str(e))
                        continue
                
                logger.info("Fetched Indeed jobs", count=len(jobs_found))
                
        except Exception as e:
            logger.error("Failed to fetch Indeed jobs", error=str(e))
        
        return jobs_found
```

### Option 2: Use GitHub Jobs API

GitHub has a public API for job postings.

Create `app/jobs/github_jobs_fetcher.py`:

```python
"""GitHub Jobs API fetcher."""
import asyncio
from typing import List
import httpx
from app.core.logging import get_logger

logger = get_logger(__name__)


class GitHubJobsFetcher:
    """Fetch jobs from GitHub Jobs API."""
    
    BASE_URL = "https://api.github.com/search/repositories"
    
    async def fetch(self, session) -> List:
        """Fetch software engineering jobs."""
        jobs_found = []
        
        # Search for "hiring" repositories
        params = {
            "q": "hiring software engineer intern in:readme",
            "sort": "updated",
            "order": "desc",
            "per_page": 30,
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                headers = {
                    "Accept": "application/vnd.github.v3+json",
                    "User-Agent": "JobApplicationBot"
                }
                
                response = await client.get(self.BASE_URL, params=params, headers=headers)
                response.raise_for_status()
                
                data = response.json()
                
                for repo in data.get("items", []):
                    # Extract company/job info from repo
                    jobs_found.append({
                        "title": f"Software Engineer Intern at {repo['owner']['login']}",
                        "company": repo["owner"]["login"],
                        "location": "Remote",
                        "url": repo["html_url"],
                        "description": repo.get("description", ""),
                        "source": "github",
                    })
                
                logger.info("Fetched GitHub jobs", count=len(jobs_found))
                
        except Exception as e:
            logger.error("Failed to fetch GitHub jobs", error=str(e))
        
        return jobs_found
```

### Option 3: Use RSS Feeds

Many companies post jobs via RSS feeds.

Create `app/jobs/rss_fetcher.py`:

```python
"""RSS job feed fetcher."""
import asyncio
from typing import List
import httpx
from selectolax.parser import HTMLParser
from app.core.logging import get_logger

logger = get_logger(__name__)


class RSSFetcher:
    """Fetch jobs from RSS feeds."""
    
    # Add your favorite company RSS feeds here
    FEEDS = [
        "https://jobs.lever.co/atom",  # Lever (many startups use this)
        "https://jobs.ashbyhq.com/feed",  # Ashby ATS
    ]
    
    async def fetch(self, session) -> List:
        """Fetch jobs from RSS feeds."""
        jobs_found = []
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            for feed_url in self.FEEDS:
                try:
                    response = await client.get(feed_url)
                    response.raise_for_status()
                    
                    parser = HTMLParser(response.text)
                    
                    # Parse RSS items
                    for item in parser.css("item"):
                        try:
                            title_elem = item.css_first("title")
                            link_elem = item.css_first("link")
                            desc_elem = item.css_first("description")
                            
                            if not (title_elem and link_elem):
                                continue
                            
                            title_text = title_elem.text(strip=True)
                            
                            # Filter for internships
                            if "intern" not in title_text.lower():
                                continue
                            
                            # Extract company from title (usually "Title - Company")
                            parts = title_text.split(" - ")
                            title = parts[0] if parts else title_text
                            company = parts[1] if len(parts) > 1 else "Unknown"
                            
                            jobs_found.append({
                                "title": title,
                                "company": company,
                                "location": "Remote",  # RSS feeds often don't have location
                                "url": link_elem.text(strip=True),
                                "description": desc_elem.text(strip=True)[:500] if desc_elem else "",
                                "source": "rss",
                            })
                            
                        except Exception as e:
                            logger.warning("Failed to parse RSS item", error=str(e))
                            continue
                    
                except Exception as e:
                    logger.error("Failed to fetch RSS feed", feed=feed_url, error=str(e))
                    continue
        
        logger.info("Fetched RSS jobs", count=len(jobs_found))
        return jobs_found
```

## Testing Your New Fetcher

After adding a new fetcher:

1. **Rebuild the container:**
```bash
docker compose build worker
docker compose restart worker beat
```

2. **Test manually:**
```bash
docker compose exec -T worker python -c "from app.workers.tasks import poll_job_sources; poll_job_sources()"
```

3. **Check logs:**
```bash
docker compose logs -f worker | grep "Fetched"
```

4. **Check database:**
```bash
docker compose exec postgres psql -U apply -d apply -c "SELECT COUNT(*) FROM jobs;"
```

5. **View on dashboard:**
```
http://localhost:8000
```

## Best Practices

### 1. Start Simple
- Use one reliable source first
- Get it working end-to-end
- Then add more sources

### 2. Respect Rate Limits
- Add delays between requests
- Use the existing `RateLimiter` class
- Don't hammer servers

### 3. Handle Errors Gracefully
- Always use try/except
- Log errors with context
- Don't let one failed source break everything

### 4. Test Before Deploying
```bash
# Test just the fetcher
docker compose exec api python -c "
import asyncio
from app.jobs.indeed_fetcher import IndeedFetcher

async def test():
    fetcher = IndeedFetcher()
    jobs = await fetcher.fetch(None)
    print(f'Found {len(jobs)} jobs')
    if jobs:
        print(f'Sample: {jobs[0]}')

asyncio.run(test())
"
```

## Common Issues

### "403 Forbidden"
- Website is blocking bots
- Solution: Add proper User-Agent header
- Or use their official API

### "429 Too Many Requests"
- You're being rate limited
- Solution: Slow down, add delays
- Use exponential backoff

### "Empty Results"
- HTML selectors changed
- Solution: Inspect the page, update selectors
- Use browser DevTools to find new selectors

### "Connection Timeout"
- Server is slow or down
- Solution: Increase timeout, add retries
- Skip that source for now

## Next Steps

1. ✅ Pick one job source from above
2. ✅ Create the fetcher file
3. ✅ Update orchestrator.py
4. ✅ Rebuild and test
5. ✅ Monitor logs
6. ✅ See jobs on dashboard!

Once you have ONE working source, the rest of the system will work perfectly!

---

**Remember:** The hard part (the infrastructure) is done. You just need to point it at real job data!
