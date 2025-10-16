"""Job ranking and fit scoring."""
from typing import Optional
import httpx
from selectolax.parser import HTMLParser
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class JobRanker:
    """Ranks jobs based on fit score."""
    
    def __init__(self):
        self.headers = {"User-Agent": settings.USER_AGENT}
    
    async def rank_job_text(
        self,
        job_text: str,
        resume_facts: dict,
    ) -> tuple[float, list[str], list[str]]:
        """
        Rank a job based on fit with resume using job text directly.
        
        Args:
            job_text: Job description or title+company text
            resume_facts: Resume data dictionary
            
        Returns:
            Tuple of (fit_score, keywords, must_have_gaps)
        """
        # Extract keywords from job text
        jd_keywords = self._extract_keywords(job_text)
        
        # Extract skills from resume
        resume_skills = set()
        for skill in resume_facts.get("skills", []):
            resume_skills.add(skill.lower())
        
        # Add skills from projects
        for project in resume_facts.get("projects", []):
            for tech in project.get("tech", []):
                resume_skills.add(tech.lower())
        
        # Calculate fit score based on keyword overlap
        fit_score, must_have_gaps = self._calculate_fit(
            job_text,
            jd_keywords,
            resume_skills,
        )
        
        logger.info(
            "Ranked job from text",
            fit_score=fit_score,
            keywords_count=len(jd_keywords),
            gaps_count=len(must_have_gaps),
        )
        
        return fit_score, jd_keywords, must_have_gaps
    
    async def rank_job(
        self,
        job_url: str,
        resume_facts: dict,
    ) -> tuple[float, list[str], list[str]]:
        """
        Rank a job based on fit with resume.
        
        Returns:
            Tuple of (fit_score, keywords, must_have_gaps)
        """
        # Fetch job description
        jd_text = await self._fetch_jd(job_url)
        if not jd_text:
            logger.warning("Could not fetch JD", url=job_url)
            return 0.0, [], ["Could not fetch job description"]
        
        return await self.rank_job_text(jd_text, resume_facts)
    
    async def _fetch_jd(self, url: str) -> Optional[str]:
        """Fetch job description from URL."""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=self.headers, follow_redirects=True)
                response.raise_for_status()
                
                tree = HTMLParser(response.text)
                
                # Try common JD selectors
                selectors = [
                    "div.job-description",
                    "div.description",
                    "div[class*='description']",
                    "div[class*='job-detail']",
                    "article",
                    "main",
                ]
                
                for selector in selectors:
                    elem = tree.css_first(selector)
                    if elem:
                        return elem.text(strip=True)
                
                # Fall back to body text
                body = tree.css_first("body")
                return body.text(strip=True) if body else None
        
        except Exception as e:
            logger.error("Failed to fetch JD", url=url, error=str(e))
            return None
    
    def _extract_keywords(self, text: str) -> list[str]:
        """Extract relevant keywords from job description."""
        text_lower = text.lower()
        
        # Common tech keywords to look for
        tech_keywords = [
            "python", "java", "javascript", "typescript", "react", "node",
            "fastapi", "django", "flask", "sql", "postgresql", "mongodb",
            "aws", "gcp", "azure", "docker", "kubernetes", "git",
            "machine learning", "data science", "ai", "deep learning",
            "rest api", "graphql", "microservices", "ci/cd",
            "agile", "scrum", "testing", "playwright", "selenium",
        ]
        
        found_keywords = []
        for keyword in tech_keywords:
            if keyword in text_lower:
                found_keywords.append(keyword)
        
        return found_keywords[:20]  # Limit to top 20
    
    def _calculate_fit(
        self,
        jd_text: str,
        jd_keywords: list[str],
        resume_skills: set[str],
    ) -> tuple[float, list[str]]:
        """Calculate fit score and identify gaps."""
        jd_lower = jd_text.lower()
        
        # Find which keywords from JD are in resume
        matched_keywords = []
        missing_keywords = []
        
        for keyword in jd_keywords:
            if keyword.lower() in resume_skills:
                matched_keywords.append(keyword)
            else:
                missing_keywords.append(keyword)
        
        # Calculate base score from keyword overlap
        if jd_keywords:
            keyword_score = len(matched_keywords) / len(jd_keywords)
        else:
            keyword_score = 0.5  # Neutral if no keywords found
        
        # Boost for internship/entry level roles
        if any(word in jd_lower for word in ["internship", "intern", "entry level", "new grad"]):
            keyword_score = min(1.0, keyword_score + 0.2)
        
        # Identify must-have gaps (mentioned with "required" or "must have")
        must_have_gaps = []
        for keyword in missing_keywords:
            if f"required {keyword}" in jd_lower or f"must have {keyword}" in jd_lower:
                must_have_gaps.append(keyword)
        
        # Penalize for must-have gaps
        if must_have_gaps:
            gap_penalty = len(must_have_gaps) * 0.1
            keyword_score = max(0.0, keyword_score - gap_penalty)
        
        return round(keyword_score, 3), must_have_gaps
