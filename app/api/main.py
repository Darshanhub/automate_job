"""FastAPI application."""
import json
from typing import Optional, List
from fastapi import FastAPI, HTTPException, Depends, Request, Header, UploadFile, File
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, select
from app.db import get_session, Job, Profile, Application, Setting
import os
import tempfile
from pathlib import Path
from app.schemas import (
    ProfileUpdate,
    SettingsUpdate,
    DryRunRequest,
    HealthResponse,
    JobResponse,
    ApplicationResponse,
)
from app.workers.tasks import apply_request, dismiss_job
from app.core.config import settings
from app.core.logging import setup_logging, get_logger
import hmac
import hashlib

# Setup logging
setup_logging(settings.LOG_LEVEL)
logger = get_logger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Apply-On-Yes",
    description="Automated job application system with Gemini Computer Use",
    version="0.1.0",
)

# Mount static files
static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
async def root():
    """Serve the frontend dashboard."""
    static_file = os.path.join(static_dir, "index.html")
    if os.path.exists(static_file):
        return FileResponse(static_file)
    return {"message": "Job Application System API"}


@app.get("/healthz", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="healthy")


@app.post("/profile")
async def update_profile(
    profile_data: ProfileUpdate,
    session: Session = Depends(get_session),
):
    """Update or create user profile."""
    user_id = settings.SLACK_USER_ID
    
    # Get or create profile
    profile = session.exec(select(Profile).where(Profile.user_id == user_id)).first()
    
    if profile:
        profile.resume_facts_json = profile_data.resume_facts_json
        profile.constraints_json = profile_data.constraints_json
        from datetime import datetime
        profile.updated_at = datetime.utcnow()
    else:
        profile = Profile(
            user_id=user_id,
            resume_facts_json=profile_data.resume_facts_json,
            constraints_json=profile_data.constraints_json,
        )
    
    session.add(profile)
    session.commit()
    session.refresh(profile)
    
    logger.info("Profile updated", user_id=user_id)
    
    return {"message": "Profile updated successfully", "user_id": user_id}


@app.post("/settings/auto-yes")
async def update_auto_yes_settings(
    settings_data: SettingsUpdate,
    session: Session = Depends(get_session),
):
    """Update auto-yes settings."""
    user_id = settings.SLACK_USER_ID
    
    # Get or create settings
    user_settings = session.exec(select(Setting).where(Setting.user_id == user_id)).first()
    
    if user_settings:
        user_settings.auto_yes_enabled = settings_data.auto_yes_enabled
        user_settings.auto_yes_threshold = settings_data.auto_yes_threshold
        from datetime import datetime
        user_settings.updated_at = datetime.utcnow()
    else:
        user_settings = Setting(
            user_id=user_id,
            auto_yes_enabled=settings_data.auto_yes_enabled,
            auto_yes_threshold=settings_data.auto_yes_threshold,
        )
    
    session.add(user_settings)
    session.commit()
    
    logger.info(
        "Settings updated",
        user_id=user_id,
        auto_yes=settings_data.auto_yes_enabled,
        threshold=settings_data.auto_yes_threshold,
    )
    
    return {
        "message": "Settings updated successfully",
        "auto_yes_enabled": settings_data.auto_yes_enabled,
        "auto_yes_threshold": settings_data.auto_yes_threshold,
    }


@app.post("/dry-run/apply")
async def dry_run_apply(
    request: DryRunRequest,
    session: Session = Depends(get_session),
):
    """
    Perform dry run of application (stops before final submit).
    """
    job = session.get(Job, request.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Trigger dry run task
    task = apply_request.delay(request.job_id, dry_run=True)
    
    logger.info("Dry run triggered", job_id=request.job_id, task_id=task.id)
    
    return {
        "message": "Dry run started",
        "job_id": request.job_id,
        "task_id": task.id,
    }


@app.get("/jobs", response_model=list[JobResponse])
async def list_jobs(
    status: Optional[str] = None,
    limit: int = 50,
    session: Session = Depends(get_session),
):
    """List jobs."""
    query = select(Job)
    
    if status:
        query = query.where(Job.status == status)
    
    query = query.order_by(Job.created_at.desc()).limit(limit)
    jobs = session.exec(query).all()
    
    return [
        JobResponse(
            id=str(job.id),
            title=job.title,
            company=job.company,
            location=job.location,
            url=job.url,
            fit_score=job.fit_score,
            status=job.status,
            created_at=job.created_at.isoformat(),
        )
        for job in jobs
    ]


@app.get("/applications", response_model=list[ApplicationResponse])
async def list_applications(
    limit: int = 50,
    session: Session = Depends(get_session),
):
    """List applications."""
    applications = session.exec(
        select(Application).order_by(Application.created_at.desc()).limit(limit)
    ).all()
    
    return [
        ApplicationResponse(
            id=str(app.id),
            job_id=str(app.job_id),
            status=app.status,
            submitted_at=app.submitted_at.isoformat() if app.submitted_at else None,
            proof_url=app.proof_url,
        )
        for app in applications
    ]


def verify_slack_signature(
    request: Request,
    x_slack_signature: str = Header(None),
    x_slack_request_timestamp: str = Header(None),
) -> dict:
    """Verify Slack request signature."""
    if not x_slack_signature or not x_slack_request_timestamp:
        raise HTTPException(status_code=400, detail="Missing Slack headers")
    
    # Get request body
    import asyncio
    body = asyncio.run(request.body())
    
    # Verify signature
    sig_basestring = f"v0:{x_slack_request_timestamp}:{body.decode()}"
    my_signature = 'v0=' + hmac.new(
        settings.SLACK_SIGNING_SECRET.encode(),
        sig_basestring.encode(),
        hashlib.sha256
    ).hexdigest()
    
    if not hmac.compare_digest(my_signature, x_slack_signature):
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    return json.loads(body)


@app.post("/slack/actions")
async def slack_actions(
    request: Request,
    session: Session = Depends(get_session),
):
    """Handle Slack interactive actions (Yes/No buttons)."""
    # Parse form data
    form_data = await request.form()
    payload_str = form_data.get("payload")
    
    if not payload_str:
        raise HTTPException(status_code=400, detail="Missing payload")
    
    payload = json.loads(payload_str)
    
    # Extract action info
    action = payload["actions"][0]
    action_id = action["action_id"]
    job_id = action["block_id"]
    
    logger.info("Slack action received", action_id=action_id, job_id=job_id)
    
    if action_id == "apply_yes":
        # Trigger application
        apply_request.delay(job_id)
        response_text = "✅ Application started! I'll notify you when it's complete."
    
    elif action_id == "apply_no":
        # Dismiss job
        dismiss_job.delay(job_id)
        response_text = "❌ Job dismissed."
    
    else:
        response_text = "Unknown action"
    
    return JSONResponse(content={"response_type": "in_channel", "text": response_text})


# New Frontend API Endpoints

@app.get("/api/jobs/pending")
async def get_pending_jobs(
    session: Session = Depends(get_session),
):
    """Get all jobs for the frontend dashboard."""
    # Get all jobs with their details
    jobs = session.exec(
        select(Job).order_by(Job.created_at.desc())
    ).all()
    
    result = []
    for job in jobs:
        result.append({
            "id": str(job.id),
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "description": job.description or '',
            "job_url": job.url,
            "source": job.source,
            "status": job.status,
            "fit_score": job.fit_score,
            "keywords": job.keywords or [],
            "salary": None,  # Not in model
            "created_at": job.created_at.isoformat() if job.created_at else None,
        })
    
    return result


@app.post("/api/jobs/{job_id}/approve")
async def approve_job(
    job_id: str,
    session: Session = Depends(get_session),
):
    """Approve a job and trigger application."""
    job = session.get(Job, job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.status != "pending":
        raise HTTPException(status_code=400, detail=f"Job is already {job.status}")
    
    # Update status to approved
    job.status = "approved"
    session.add(job)
    session.commit()
    
    # Trigger application
    apply_request.delay(job_id)
    
    logger.info("Job approved via web UI", job_id=job_id)
    
    return {"message": "Job approved successfully", "job_id": job_id}


@app.post("/api/jobs/{job_id}/reject")
async def reject_job(
    job_id: str,
    session: Session = Depends(get_session),
):
    """Reject a job."""
    job = session.get(Job, job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.status != "pending":
        raise HTTPException(status_code=400, detail=f"Job is already {job.status}")
    
    # Dismiss job
    dismiss_job.delay(job_id)
    
    logger.info("Job rejected via web UI", job_id=job_id)
    
    return {"message": "Job rejected successfully", "job_id": job_id}


@app.get("/api/profile/status")
async def get_profile_status(
    session: Session = Depends(get_session),
):
    """Check if user profile exists."""
    user_id = settings.SLACK_USER_ID
    profile = session.exec(select(Profile).where(Profile.user_id == user_id)).first()
    
    return {
        "has_profile": profile is not None,
        "user_id": user_id
    }


@app.post("/api/profile/upload-resume")
async def upload_resume(
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
):
    """Upload and parse resume PDF to create profile."""
    
    # Validate file type
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    # Save uploaded file temporarily
    temp_dir = tempfile.mkdtemp()
    temp_path = os.path.join(temp_dir, "resume.pdf")
    
    try:
        # Save file
        content = await file.read()
        with open(temp_path, 'wb') as f:
            f.write(content)
        
        logger.info("Resume uploaded", filename=file.filename, size=len(content))
        
        # Parse resume
        from app.core.resume_parser import ResumeParser
        parser = ResumeParser()
        resume_data = await parser.parse_pdf(temp_path)
        
        # Create or update profile
        user_id = settings.SLACK_USER_ID
        profile = session.exec(select(Profile).where(Profile.user_id == user_id)).first()
        
        # Prepare profile data
        resume_facts = {
            "name": resume_data.get("name"),
            "contacts": resume_data.get("contacts", {}),
            "education": resume_data.get("education", []),
            "skills": resume_data.get("skills", []),
            "projects": resume_data.get("projects", []),
            "experience": resume_data.get("experience", []),
        }
        
        constraints = resume_data.get("constraints", {
            "locations": [],
            "visa": "",
            "preferred_roles": []
        })
        
        if profile:
            profile.resume_facts_json = resume_facts
            profile.constraints_json = constraints
            from datetime import datetime
            profile.updated_at = datetime.utcnow()
        else:
            profile = Profile(
                user_id=user_id,
                resume_facts_json=resume_facts,
                constraints_json=constraints,
            )
        
        session.add(profile)
        session.commit()
        session.refresh(profile)
        
        logger.info("Profile created from resume", user_id=user_id, name=resume_data.get("name"))
        
        # Trigger ranking for all unranked jobs
        from app.workers.tasks import rank_job
        unranked_jobs = session.exec(
            select(Job).where(Job.fit_score == None)
        ).all()
        
        jobs_queued = 0
        for job in unranked_jobs:
            rank_job.delay(str(job.id))
            jobs_queued += 1
        
        logger.info("Queued jobs for ranking", count=jobs_queued)
        
        return {
            "message": "Resume parsed and profile created successfully",
            "name": resume_data.get("name"),
            "skills_count": len(resume_data.get("skills", [])),
            "projects_count": len(resume_data.get("projects", [])),
            "jobs_queued_for_ranking": jobs_queued,
        }
        
    except ValueError as e:
        logger.error("Resume parsing failed", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Resume upload failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to process resume: {str(e)}")
    finally:
        # Cleanup temp file
        try:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            os.rmdir(temp_dir)
        except:
            pass


# Legacy Slack endpoint (keep for backward compatibility)
    
    return {
        "response_type": "ephemeral",
        "text": response_text,
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler."""
    logger.error("Unhandled exception", error=str(exc), path=request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )
