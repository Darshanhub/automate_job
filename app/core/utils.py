"""Utility functions."""
import hashlib
from datetime import datetime


def compute_job_hash(title: str, company: str, location: str, url: str) -> str:
    """Compute unique hash for job deduplication."""
    content = f"{title}|{company}|{location}|{url}"
    return hashlib.sha256(content.encode()).hexdigest()


def get_today_str() -> str:
    """Get today's date as YYYY-MM-DD string."""
    return datetime.utcnow().date().isoformat()


def time_ago(dt: datetime) -> str:
    """Convert datetime to human-readable time ago string."""
    now = datetime.utcnow()
    diff = now - dt
    
    if diff.days > 0:
        return f"{diff.days}d ago"
    elif diff.seconds >= 3600:
        hours = diff.seconds // 3600
        return f"{hours}h ago"
    elif diff.seconds >= 60:
        minutes = diff.seconds // 60
        return f"{minutes}m ago"
    else:
        return "just now"
