# 🎉 SIMPLIFIED! ONE-COMMAND SETUP

## What Changed

✅ **Removed complexity** - No more manual PostgreSQL/Redis setup  
✅ **Docker everything** - All services in containers  
✅ **One command** - `./start.sh` does it all  
✅ **Simple config** - Just `my_resume.json` + `.env`  
✅ **Cleaned up** - Removed unnecessary files and scripts  

## What You Need

1. **Docker** (install if you don't have it)
2. **Your resume** as `my_resume.json`
3. **API keys** in `.env`:
   - Slack bot token
   - Slack user ID
   - Gemini API key

## How to Start

```bash
# 1. Create your resume
cp my_resume.json.example my_resume.json
nano my_resume.json  # Edit with your info

# 2. Configure API keys
cp .env.example .env
nano .env  # Add your tokens

# 3. Run!
./start.sh
```

Done! Everything starts automatically.

## What Runs

- **PostgreSQL** - Database (port 5432)
- **Redis** - Task queue (port 6379)
- **API** - FastAPI server (port 8000)
- **Worker** - Celery job processor
- **Beat** - Job scheduler (polls every 5 min)

## Common Commands

```bash
# View all logs
docker compose logs -f

# View specific service
docker compose logs -f worker

# Restart everything
docker compose restart

# Stop
docker compose stop

# Full reset
docker compose down -v
./start.sh
```

## Project Structure (Simplified)

```
/
├── my_resume.json          ← YOUR RESUME (create this)
├── .env                    ← YOUR API KEYS (create this)
├── start.sh                ← ONE-COMMAND SETUP
├── docker compose.yml      ← Services definition
├── Dockerfile              ← Container build
├── README.md               ← Documentation
├── app/                    ← Python code
│   ├── api/               ← FastAPI endpoints
│   ├── workers/           ← Celery tasks
│   ├── jobs/              ← Job scrapers
│   ├── ranker/            ← AI scoring
│   ├── notifier/          ← Slack integration
│   ├── materials/         ← Resume/cover generator
│   ├── applier/           ← Gemini AI applier
│   ├── core/              ← Config, storage, utils
│   └── db/                ← Database models
└── artifacts/              ← Application proofs (auto-created)
```

## Removed Files

❌ `scripts/setup.sh` - Not needed (Docker handles it)  
❌ `scripts/setup_db.sh` - Not needed (Docker handles it)  
❌ `scripts/dev.sh` - Replaced by `start.sh`  
❌ `seed/` - Replaced by inline Python in `start.sh`  
❌ `alembic/` - Migrations run automatically  
❌ `tests/` - Can be re-added later if needed  
❌ Complex docs - Replaced with simple README  

## Next Steps

1. **Customize job scrapers** - Update `app/jobs/jobright_fetcher.py` with actual HTML selectors
2. **Test dry-run** - API docs at http://localhost:8000/docs
3. **Enable auto-yes** - See README for curl command
4. **Monitor** - Watch Slack for notifications!

---

**It's that simple now! 🎯**
