# 🚀 Quick Start Guide

## ✅ Your System is Running!

All services are up and the LinkedIn job fetcher (demo mode) is working. Here's what to do next:

## 1️⃣ Open the Dashboard

```bash
# Open in your browser:
http://localhost:8000
```

You should see 4 demo jobs from Google, Meta, Amazon, and Microsoft!

## 2️⃣ Upload Your Resume

**IMPORTANT**: The system needs your resume to rank jobs and auto-fill applications.

1. Go to http://localhost:8000
2. Find the "Upload Resume" section at the top
3. Drag and drop your PDF resume OR click to browse
4. Wait for the AI to parse it (takes ~5 seconds)
5. You'll see a success message when done

## 3️⃣ Wait for Jobs to be Ranked

Once you upload your resume:
- The worker will automatically rank all existing jobs
- Each job gets a fit score (0-100) based on your resume
- Jobs will show on the dashboard with color-coded scores:
  - 🟢 Green (80-100): Excellent fit
  - 🟡 Yellow (60-79): Good fit
  - 🟠 Orange (40-59): Fair fit
  - 🔴 Red (0-39): Poor fit

## 4️⃣ Review Jobs on Dashboard

Jobs will appear with:
- Title, company, location
- Fit score percentage
- "Approve ✓" and "Reject ✗" buttons
- Expandable description section

## 5️⃣ Approve or Reject Jobs

**Option A - Manual Review:**
- Click "Approve ✓" for jobs you want to apply to
- Click "Reject ✗" for jobs you don't want
- Approved jobs will trigger the auto-applier

**Option B - Auto-Approve (Already Configured):**
- Jobs with fit score >= 85% are auto-approved
- They go straight to the application queue

## 🔄 Automated Polling

The system automatically polls for new jobs every 5 minutes.

## �� Current Status

```bash
# Check services
docker compose ps

# Check jobs
docker compose exec postgres psql -U apply -d apply -c "SELECT status, COUNT(*) FROM jobs GROUP BY status;"

# Check profile
docker compose exec postgres psql -U apply -d apply -c "SELECT name, email FROM profiles;"
```

## �� Using Real LinkedIn Jobs

Currently using demo jobs. To fetch real LinkedIn jobs, you'll need to:
- Modify linkedin_fetcher.py to use Playwright (browser automation)
- Or use LinkedIn's official API
- Or switch to other job boards (RemoteOK, Indeed RSS, etc.)

See MONITORING.md for detailed commands and troubleshooting.
