"""Database models for the job application system."""
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlmodel import Field, SQLModel, JSON, Column
from sqlalchemy.dialects.postgresql import JSONB


class Job(SQLModel, table=True):
    """Job listing from external sources."""
    
    __tablename__ = "jobs"
    
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    source: str = Field(index=True)  # e.g., "jobright", "intern_list"
    title: str
    company: str = Field(index=True)
    location: str
    description: Optional[str] = None  # Job description
    url: str  # Job details page
    apply_url: Optional[str] = None  # Direct application URL
    posted_at: Optional[datetime] = None
    hash: str = Field(unique=True, index=True)  # sha256(title|company|location|url)
    status: str = Field(default="new", index=True)  # new, ranked, notified, dismissed, applied
    fit_score: Optional[float] = None
    keywords: list[str] = Field(default=[], sa_column=Column(JSON))
    must_have_gaps: list[str] = Field(default=[], sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Profile(SQLModel, table=True):
    """User profile with resume facts and constraints."""
    
    __tablename__ = "profiles"
    
    user_id: str = Field(primary_key=True)
    resume_facts_json: dict = Field(sa_column=Column(JSONB))
    constraints_json: dict = Field(default={}, sa_column=Column(JSONB))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Application(SQLModel, table=True):
    """Application submission record with proof artifacts."""
    
    __tablename__ = "applications"
    
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    job_id: UUID = Field(foreign_key="jobs.id", index=True)
    status: str = Field(index=True)  # pending, submitted, failed, captcha_blocked, dry_run
    submitted_at: Optional[datetime] = None
    proof_url: Optional[str] = None  # URL to confirmation screenshot
    actions_json: list[dict] = Field(default=[], sa_column=Column(JSONB))
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Setting(SQLModel, table=True):
    """User-specific settings for automation behavior."""
    
    __tablename__ = "settings"
    
    user_id: str = Field(primary_key=True)
    auto_yes_enabled: bool = Field(default=False)
    auto_yes_threshold: float = Field(default=0.85)
    notifications_channel: str = Field(default="dm")  # dm, channel_id
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class DailyStats(SQLModel, table=True):
    """Track daily submission counts for rate limiting."""
    
    __tablename__ = "daily_stats"
    
    date: str = Field(primary_key=True)  # YYYY-MM-DD
    user_id: str = Field(primary_key=True)
    submissions_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
