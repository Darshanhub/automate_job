"""Database session management."""
from sqlmodel import Session, create_engine
from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.LOG_LEVEL == "DEBUG",
    pool_pre_ping=True,
)


def get_session():
    """Get database session."""
    with Session(engine) as session:
        yield session
