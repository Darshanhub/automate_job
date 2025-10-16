"""Base fetcher interface."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class JobListing:
    """Parsed job listing data."""
    title: str
    company: str
    location: str
    url: str
    apply_url: Optional[str]
    posted_at: Optional[datetime]
    source: str


class BaseFetcher(ABC):
    """Abstract base class for job fetchers."""
    
    @property
    @abstractmethod
    def source_name(self) -> str:
        """Return the name of the source."""
        pass
    
    @abstractmethod
    async def fetch_listings(self) -> list[JobListing]:
        """Fetch job listings from the source."""
        pass
