"""Compliance and safety utilities."""
import tldextract
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def allowed_to_apply(url: str) -> tuple[bool, str]:
    """
    Check if application to URL is allowed based on compliance rules.
    
    Returns:
        Tuple of (allowed: bool, reason: str)
    """
    # Kill switch check
    if settings.KILL_SWITCH:
        return False, "Kill switch is enabled"
    
    # Extract domain
    extracted = tldextract.extract(url)
    domain = extracted.registered_domain
    
    if not domain:
        return False, "Invalid URL - no domain found"
    
    # Denylist check
    if domain in settings.denylist_domains_set:
        return False, f"Domain {domain} is in denylist"
    
    # Allowlist check
    if domain not in settings.allowlist_domains_set:
        return False, f"Domain {domain} is not in allowlist"
    
    return True, "OK"


def is_compliance_mode() -> bool:
    """Check if compliance mode is enabled."""
    return settings.COMPLIANCE_MODE


def check_daily_limit(current_count: int) -> tuple[bool, str]:
    """
    Check if daily submission limit is reached.
    
    Returns:
        Tuple of (allowed: bool, reason: str)
    """
    if current_count >= settings.MAX_SUBMITS_PER_DAY:
        return False, f"Daily limit of {settings.MAX_SUBMITS_PER_DAY} submissions reached"
    return True, "OK"
