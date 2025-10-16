"""Celery application configuration."""
from celery import Celery
from celery.schedules import crontab
from app.core.config import settings
import os

# Create Celery app
celery_app = Celery(
    "apply_on_yes",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.workers.tasks"],
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes
    task_soft_time_limit=240,  # 4 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=50,
)

# Beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    "poll-job-sources": {
        "task": "app.workers.tasks.poll_job_sources",
        "schedule": float(settings.POLL_INTERVAL_SECONDS),
    },
}
