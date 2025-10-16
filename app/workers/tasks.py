"""Celery tasks for job processing pipeline."""
from pathlib import Path
from typing import Optional
from celery import Task
from sqlmodel import Session, select
from app.workers.celery_app import celery_app
from app.db.models import Job, Profile, Application, Setting, DailyStats
from app.db.session import engine
from app.jobs.orchestrator import JobOrchestrator
from app.ranker import JobRanker
from app.notifier import SlackNotifier
from app.materials import MaterialsGenerator
from app.applier import PlaywrightExecutor
from app.core.config import settings
from app.core.compliance import allowed_to_apply, check_daily_limit
from app.core.utils import time_ago, get_today_str
from app.core.logging import get_logger
from datetime import datetime

logger = get_logger(__name__)


@celery_app.task(name="app.workers.tasks.poll_job_sources")
def poll_job_sources():
    """Periodic task to poll job sources for new listings."""
    logger.info("Starting job source polling")
    
    with Session(engine) as session:
        orchestrator = JobOrchestrator()
        
        # Fetch new jobs (async function, need to run in event loop)
        import asyncio
        new_jobs = asyncio.run(orchestrator.fetch_all(session))
        
        logger.info("Polling complete", new_jobs=len(new_jobs))
        
        # Enqueue ranking for new jobs
        for job in new_jobs:
            rank_job.delay(str(job.id))
    
    return {"new_jobs": len(new_jobs)}


@celery_app.task(name="app.workers.tasks.rank_job")
def rank_job(job_id: str):
    """Rank a job based on fit score."""
    logger.info("Ranking job", job_id=job_id)
    
    with Session(engine) as session:
        # Get job
        job = session.get(Job, job_id)
        if not job:
            logger.error("Job not found", job_id=job_id)
            return
        
        # Get profile
        profile = session.exec(select(Profile).where(Profile.user_id == settings.SLACK_USER_ID)).first()
        if not profile:
            logger.error("Profile not found")
            return
        
        # Rank job
        ranker = JobRanker()
        import asyncio
        
        # Use description if available, otherwise use title + company
        job_text = job.description if job.description else f"{job.title} at {job.company} in {job.location}"
        
        fit_score, keywords, must_have_gaps = asyncio.run(
            ranker.rank_job_text(job_text, profile.resume_facts_json)
        )
        
        # Update job
        job.fit_score = fit_score
        job.keywords = keywords
        job.must_have_gaps = must_have_gaps
        job.status = "ranked"
        job.updated_at = datetime.utcnow()
        session.add(job)
        session.commit()
        
        logger.info(
            "Job ranked",
            job_id=job_id,
            fit_score=fit_score,
            keywords_count=len(keywords),
        )
        
        # If fit score is above threshold, notify
        if fit_score >= settings.FIT_THRESHOLD:
            notify_yes_no.delay(job_id, fit_score)
    
    return {"job_id": job_id, "fit_score": fit_score}


@celery_app.task(name="app.workers.tasks.notify_yes_no")
def notify_yes_no(job_id: str, fit_score: float):
    """Mark job as pending for web UI review."""
    logger.info("Marking job as pending for review", job_id=job_id, fit_score=fit_score)
    
    with Session(engine) as session:
        # Get job
        job = session.get(Job, job_id)
        if not job:
            logger.error("Job not found", job_id=job_id)
            return
        
        # Get settings
        setting = session.exec(select(Setting).where(Setting.user_id == settings.SLACK_USER_ID)).first()
        
        # Check for auto-yes
        if setting and setting.auto_yes_enabled and fit_score >= setting.auto_yes_threshold:
            logger.info("Auto-yes triggered", job_id=job_id, fit_score=fit_score)
            job.status = "approved"
            session.add(job)
            session.commit()
            apply_request.delay(job_id)
            return
        
        # Mark as pending for web UI review
        job.status = "pending"
        job.updated_at = datetime.utcnow()
        session.add(job)
        session.commit()
        
        logger.info("Job marked as pending for web UI", job_id=job_id)
    
    return {"job_id": job_id, "status": "pending"}


@celery_app.task(name="app.workers.tasks.apply_request")
def apply_request(job_id: str, dry_run: bool = False):
    """Process application request (from Yes button or auto-yes)."""
    logger.info("Processing apply request", job_id=job_id, dry_run=dry_run)
    
    with Session(engine) as session:
        # Get job
        job = session.get(Job, job_id)
        if not job:
            logger.error("Job not found", job_id=job_id)
            return
        
        # Safety checks
        if not job.apply_url:
            logger.error("No apply URL", job_id=job_id)
            return
        
        # Compliance check
        allowed, reason = allowed_to_apply(job.apply_url)
        if not allowed:
            logger.warning("Application not allowed", job_id=job_id, reason=reason)
            return
        
        # Daily limit check
        today = get_today_str()
        stats = session.exec(
            select(DailyStats).where(
                DailyStats.date == today,
                DailyStats.user_id == settings.SLACK_USER_ID,
            )
        ).first()
        
        current_count = stats.submissions_count if stats else 0
        allowed, reason = check_daily_limit(current_count)
        if not allowed:
            logger.warning("Daily limit reached", job_id=job_id)
            return
        
        # Get profile
        profile = session.exec(select(Profile).where(Profile.user_id == settings.SLACK_USER_ID)).first()
        if not profile:
            logger.error("Profile not found")
            return
        
        # Generate materials
        materials_dir = Path(f"artifacts/{job_id}/materials")
        materials_dir.mkdir(parents=True, exist_ok=True)
        
        generator = MaterialsGenerator()
        resume_path = generator.generate_resume(
            resume_facts=profile.resume_facts_json,
            job_title=job.title,
            company=job.company,
            keywords=job.keywords,
            output_path=materials_dir / "resume.pdf",
        )
        
        cover_letter_path = generator.generate_cover_letter(
            resume_facts=profile.resume_facts_json,
            job_title=job.title,
            company=job.company,
            output_path=materials_dir / "cover_letter.txt",
        )
        
        # Execute application
        executor = PlaywrightExecutor()
        import asyncio
        success, proof_url, actions_log = asyncio.run(
            executor.apply_to_job(
                job_id=job_id,
                apply_url=job.apply_url,
                title=job.title,
                company=job.company,
                resume_path=resume_path,
                cover_letter_path=cover_letter_path,
                profile=profile.resume_facts_json,
                dry_run=dry_run,
            )
        )
        
        # Create application record
        application = Application(
            job_id=job.id,
            status="submitted" if success and not dry_run else "dry_run" if dry_run else "failed",
            submitted_at=datetime.utcnow() if success and not dry_run else None,
            proof_url=proof_url,
            actions_json=actions_log,
        )
        session.add(application)
        
        # Update job status
        job.status = "applied" if success and not dry_run else "dry_run" if dry_run else "failed"
        job.updated_at = datetime.utcnow()
        session.add(job)
        
        # Update daily stats
        if success and not dry_run:
            if stats:
                stats.submissions_count += 1
                stats.updated_at = datetime.utcnow()
            else:
                stats = DailyStats(
                    date=today,
                    user_id=settings.SLACK_USER_ID,
                    submissions_count=1,
                )
            session.add(stats)
        
        session.commit()
        
        logger.info(
            "Application complete",
            job_id=job_id,
            success=success,
            dry_run=dry_run,
        )
    
    return {"job_id": job_id, "success": success}


@celery_app.task(name="app.workers.tasks.dismiss_job")
def dismiss_job(job_id: str):
    """Mark job as dismissed."""
    logger.info("Dismissing job", job_id=job_id)
    
    with Session(engine) as session:
        job = session.get(Job, job_id)
        if job:
            job.status = "dismissed"
            job.updated_at = datetime.utcnow()
            session.add(job)
            session.commit()
    
    return {"job_id": job_id, "dismissed": True}
