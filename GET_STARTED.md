# 🚀 Get Started in 3 Steps

## Prerequisites

- Docker installed ([get it here](https://docs.docker.com/get-docker/))
- Gemini API key ([get here](https://aistudio.google.com))

## Step 1: Add Your Resume

```bash
cp my_resume.json.example my_resume.json
nano my_resume.json  # or use your favorite editor
```

Fill in with YOUR real information (education, skills, projects).

## Step 2: Add API Keys

```bash
cp .env.example .env
nano .env
```

Required field:
- `GEMINI_API_KEY` - Your Gemini API key

Optional (for storing application proofs):
- `GCS_BUCKET` / `GCS_CREDENTIALS_PATH` - Google Cloud Storage
- `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `AWS_BUCKET` - Amazon S3

## Step 3: Start!

```bash
./start.sh
```

That's it! The system will:
- Build containers
- Start all services
- Load your resume
- Begin monitoring jobs

## Verify It's Working

Open your browser and go to:
```
http://localhost:8000
```

You should see the **Job Application Dashboard** with a beautiful UI!

Or check the API health:
```bash
curl http://localhost:8000/healthz

# View logs
docker compose logs -f
```

## What Happens Next?

Every 5 minutes, the system will:
1. Check job boards for new internships
2. Score them against your resume (0-100%)
3. Show high-scoring jobs on the web dashboard
4. Wait for you to click **✓ Yes, Apply** or **✗ No, Skip**
5. If **Yes**, automatically apply using Gemini AI
6. Save proof artifacts to the `artifacts/` folder

## Enable Auto-Apply (Optional)

Skip the Yes/No clicks for high-scoring jobs and let the system apply automatically:

```bash
curl -X POST http://localhost:8000/settings/auto-yes \
  -H "Content-Type: application/json" \
  -d '{"auto_yes_enabled": true, "auto_yes_threshold": 0.85}'
```

Now jobs scoring ≥85% will apply automatically without requiring your approval!

## Dashboard Features

- **Real-time Stats**: See pending, approved, applied, and rejected job counts
- **Filter & Sort**: Filter by status, sort by fit score or date
- **Job Details**: View full description, keywords, company, location
- **One-Click Actions**: Approve or reject with a single click
- **Auto-refresh**: Dashboard updates every 30 seconds

## Useful Commands

```bash
# Stop services
docker compose stop

# Start services
docker compose start

# Restart
docker compose restart

# View logs
docker compose logs -f

# Full reset
docker compose down -v
./start.sh
```

## Troubleshooting

### Docker not running?
```bash
sudo systemctl start docker
```

### Can't build containers?
```bash
docker compose build --no-cache
```

### Services won't start?
```bash
docker compose down -v
docker compose up
```

## Next Steps

- See [README.md](README.md) for full documentation
- See [SETUP.md](SETUP.md) for what changed
- Check `artifacts/` folder for application proofs
- Access the dashboard at http://localhost:8000

---

**That's all you need to know to get started!** 🎯

## Screenshots

### Dashboard View
The web dashboard shows:
- 📊 Real-time statistics (pending, approved, applied, rejected)
- 🎯 Fit scores with color-coded indicators
- 🏷️ Matched keywords from your resume
- 📝 Job descriptions with expand/collapse
- ✓/✗ One-click approval buttons

### How It Works
1. Jobs appear automatically in the "Pending Review" tab
2. Review the fit score, keywords, and description
3. Click **✓ Yes, Apply** to approve
4. System generates tailored resume + cover letter
5. Gemini AI fills out the application automatically
6. Proof saved to `artifacts/{job_id}/` with screenshots
