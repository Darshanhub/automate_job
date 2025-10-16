"""Pydantic schemas for API."""
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class ProfileUpdate(BaseModel):
    """Profile update request."""
    resume_facts_json: dict
    constraints_json: Optional[dict] = {}


class SettingsUpdate(BaseModel):
    """Settings update request."""
    auto_yes_enabled: bool
    auto_yes_threshold: float = Field(ge=0.0, le=1.0)


class DryRunRequest(BaseModel):
    """Dry run request."""
    job_id: str


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str = "0.1.0"


class JobResponse(BaseModel):
    """Job response."""
    id: str
    title: str
    company: str
    location: str
    url: str
    fit_score: Optional[float]
    status: str
    created_at: str


class ApplicationResponse(BaseModel):
    """Application response."""
    id: str
    job_id: str
    status: str
    submitted_at: Optional[str]
    proof_url: Optional[str]
