# 🔍 How to Monitor Your Job Application System

## Quick Status Check

### 1. Check All Services Are Running
```bash
docker compose ps
```
You should see all 5 services running:
- ✅ apply-api (port 8000)
- ✅ apply-worker
- ✅ apply-beat
- ✅ apply-postgres
- ✅ apply-redis

### 2. Check the Web Dashboard
Open your browser: **http://localhost:8000**

You should see:
- Upload resume section (if no profile)
- Statistics cards
- Job listings (if any jobs found)

### 3. Check API Health
```bash
curl http://localhost:8000/healthz
```
Should return: `{"status":"healthy"}`

## Verify Job Fetching

### Check if Polling is Running
```bash
# View beat scheduler logs (shows when tasks are triggered)
docker compose logs -f beat

# View worker logs (shows actual job fetching)
docker compose logs -f worker
```

### Manually Trigger Job Poll (Test)
```bash
docker compose exec -T worker python -c "from app.workers.tasks import poll_job_sources; poll_job_sources()"
```

This will:
1. Fetch from Jobright
2. Fetch from Intern List
3. Show how many jobs found
4. Display any errors

### Check Database for Jobs
```bash
docker compose exec -T postgres psql -U apply -d apply -c "SELECT COUNT(*) as total_jobs, status, COUNT(*) FROM jobs GROUP BY status;"
```

Or get all jobs:
```bash
docker compose exec -T postgres psql -U apply -d apply -c "SELECT title, company, status, fit_score FROM jobs LIMIT 10;"
```

## View Real-Time Logs

### All Services
```bash
docker compose logs -f
```

### Specific Service
```bash
# API logs (web requests)
docker compose logs -f api

# Worker logs (job processing)
docker compose logs -f worker

# Beat logs (scheduler)
docker compose logs -f beat
```

### Filter Logs
```bash
# Only show errors
docker compose logs -f | grep -i error

# Only show job-related activity  
docker compose logs -f worker | grep -i "job\|fetch\|poll"

# Only show application submissions
docker compose logs -f worker | grep -i "apply\|submit"
```

## Check API Endpoints

### Get All Jobs
```bash
curl http://localhost:8000/api/jobs/pending | jq
```

### Check Profile Status
```bash
curl http://localhost:8000/api/profile/status
```

Should return:
```json
{
  "has_profile": true,
  "user_id": "default-user"
}
```

### Test Resume Upload (if no profile)
```bash
curl -X POST http://localhost:8000/api/profile/upload-resume \
  -F "file=@/path/to/your/resume.pdf"
```

## Monitoring Job Flow

The complete flow is:

### 1. Polling (Every 5 Minutes)
```bash
# Check beat is scheduling polls
docker compose logs beat | grep "poll-job-sources"
```

### 2. Fetching
```bash
# Check worker is fetching jobs
docker compose logs worker | grep "Fetching from source"
```

### 3. Ranking
```bash
# Check jobs are being scored
docker compose logs worker | grep "Ranking job"
```

### 4. Pending Review
```bash
# Check dashboard or API
curl http://localhost:8000/api/jobs/pending
```

### 5. Approval/Rejection
- Click buttons on dashboard at http://localhost:8000
- Or use API:
```bash
# Approve a job
curl -X POST http://localhost:8000/api/jobs/{job_id}/approve

# Reject a job
curl -X POST http://localhost:8000/api/jobs/{job_id}/reject
```

### 6. Application
```bash
# Check application attempts
docker compose logs worker | grep "apply_request"
```

### 7. Proof Artifacts
```bash
# Check saved screenshots
ls -la artifacts/
```

## Common Issues

### No Jobs Appearing?

**Reason 1: Job fetchers have placeholder selectors**
```bash
# Check fetch errors
docker compose logs worker | grep "Failed to fetch"
```

The default job fetchers have placeholder HTML selectors that need customization for actual job boards.

**Reason 2: Profile not created**
```bash
curl http://localhost:8000/api/profile/status
```
If `has_profile: false`, upload your resume at http://localhost:8000

**Reason 3: Polling not started yet**
Wait 5 minutes or manually trigger:
```bash
docker compose exec -T worker python -c "from app.workers.tasks import poll_job_sources; poll_job_sources()"
```

### Beat Not Scheduling Tasks?

Check beat logs for errors:
```bash
docker compose logs beat | tail -50
```

Restart beat:
```bash
docker compose restart beat
```

### Worker Not Processing?

Check worker logs:
```bash
docker compose logs worker | tail -100
```

Check Redis connection:
```bash
docker compose exec redis redis-cli PING
```
Should return: `PONG`

## Performance Metrics

### Task Queue Status
```bash
docker compose exec redis redis-cli -c "LLEN celery"
```

### Database Size
```bash
docker compose exec postgres psql -U apply -d apply -c "\dt+"
```

### Container Resource Usage
```bash
docker stats
```

## Enable Auto-Apply

Once you've verified jobs are being fetched:

```bash
curl -X POST http://localhost:8000/settings/auto-yes \
  -H "Content-Type: application/json" \
  -d '{"auto_yes_enabled": true, "auto_yes_threshold": 0.85}'
```

Now jobs scoring ≥85% will apply automatically!

## Debugging Tips

### 1. Start Fresh
```bash
# Stop everything and clear data
docker compose down -v

# Rebuild and start
docker compose build
docker compose up -d

# Check logs
docker compose logs -f
```

### 2. Check Environment Variables
```bash
docker compose exec api env | grep -E "GEMINI|REDIS|DATABASE"
```

### 3. Test Database Connection
```bash
docker compose exec api python -c "from app.db import engine; print('DB connected:', engine)"
```

### 4. Test Gemini API
```bash
docker compose exec api python -c "from app.core.config import settings; print('Gemini Key:', settings.GEMINI_API_KEY[:10] + '...')"
```

## Production Monitoring

For production deployment, consider:

1. **Logging Service**: Ship logs to Datadog, CloudWatch, or ELK
2. **Metrics**: Add Prometheus + Grafana
3. **Alerts**: Set up alerts for:
   - Worker failures
   - Database errors
   - API 5xx errors
   - Queue backlog > threshold
4. **Health Checks**: External monitoring (UptimeRobot, etc.)

---

**Your system is working if:**
- ✅ All containers are running
- ✅ Dashboard loads at http://localhost:8000
- ✅ Manual poll returns job data (even if 0 jobs)
- ✅ No ERROR logs in worker/api
- ✅ Profile exists or upload works

**Next:** Customize job fetchers in `app/jobs/` to match real job boards!
