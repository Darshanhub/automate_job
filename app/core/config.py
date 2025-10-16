"""Application configuration."""
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # Database
    DATABASE_URL: str
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Slack (optional - for legacy support)
    SLACK_BOT_TOKEN: str = ""
    SLACK_SIGNING_SECRET: str = ""
    SLACK_USER_ID: str = "default-user"
    
    # Storage
    STORAGE_BACKEND: Literal["gcs", "s3", "local"] = "local"
    GCS_BUCKET: str = ""
    GCS_CREDENTIALS_PATH: str = ""
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_BUCKET: str = ""
    AWS_REGION: str = "us-west-2"
    
    # Gemini
    GEMINI_API_KEY: str
    GEMINI_MODEL: str = "gemini-2.0-flash-exp"
    
    # Scoring
    AUTO_YES_THRESHOLD: float = 0.85
    FIT_THRESHOLD: float = 0.65
    
    # Polling
    POLL_INTERVAL_SECONDS: int = 300
    
    # Compliance & Safety
    ALLOWLIST_DOMAINS: str = "lever.co,greenhouse.io,workday.com,myworkdayjobs.com,jobvite.com"
    DENYLIST_DOMAINS: str = "indeed.com,linkedin.com"
    MAX_SUBMITS_PER_DAY: int = 10
    KILL_SWITCH: bool = False
    
    # Rate Limiting
    USER_AGENT: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    MAX_REQUESTS_PER_MIN: int = 30
    REQUEST_DELAY_MS: int = 800
    
    # Compliance
    COMPLIANCE_MODE: bool = True
    
    # Application
    LOG_LEVEL: str = "INFO"
    ENVIRONMENT: str = "development"
    
    @property
    def allowlist_domains_set(self) -> set[str]:
        """Get allowlist domains as a set."""
        return set(d.strip() for d in self.ALLOWLIST_DOMAINS.split(",") if d.strip())
    
    @property
    def denylist_domains_set(self) -> set[str]:
        """Get denylist domains as a set."""
        return set(d.strip() for d in self.DENYLIST_DOMAINS.split(",") if d.strip())


settings = Settings()
