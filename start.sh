#!/bin/bash
# One-command setup script

set -e

echo "🚀 Apply-On-Yes Setup"
echo "===================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed!"
    echo ""
    echo "Install Docker:"
    echo "  Ubuntu: curl -fsSL https://get.docker.com | sh"
    echo "  Other: https://docs.docker.com/get-docker/"
    exit 1
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose is not installed!"
    echo ""
    echo "Install Docker Compose:"
    echo "  sudo apt install docker-compose-plugin"
    exit 1
fi

echo "✓ Docker is installed"
echo ""

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo ""
    echo "⚠️  IMPORTANT: Edit .env with your credentials:"
    echo "   - GEMINI_API_KEY (REQUIRED)"
    echo "   - GCS/AWS storage credentials (optional)"
    echo ""
    echo "Run this script again after updating .env"
    exit 0
fi

# Check if profile exists
if [ ! -f "my_resume.json" ]; then
    echo "📋 No resume found!"
    echo ""
    echo "You have two options:"
    echo ""
    echo "Option 1: Upload PDF through web dashboard (EASIER)"
    echo "   → Start the system and go to http://localhost:8000"
    echo "   → Upload your resume PDF"
    echo "   → AI will automatically extract your information"
    echo ""
    echo "Option 2: Create my_resume.json manually"
    echo "   → Copy from my_resume.json.example"
    echo "   → Fill in your information"
    echo ""
    read -p "Continue without resume? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Setup cancelled. Create my_resume.json or start the system to upload a PDF."
        exit 0
    fi
    echo "✓ Continuing without resume (you can upload later via web UI)"
fi

echo "✓ Configuration files ready"
echo ""

# Build and start services
echo "🏗️  Building Docker containers..."
docker compose build

echo ""
echo "🚀 Starting services..."
docker compose up -d

echo ""
echo "⏳ Waiting for services to be ready..."
sleep 10

# Run migrations
echo "🗄️  Setting up database..."
docker compose exec -T api python - << 'PYTHON'
from sqlmodel import SQLModel
from app.db import engine

# Create all tables
SQLModel.metadata.create_all(engine)
print("✓ Database tables created")
PYTHON

# Seed profile if my_resume.json exists
if [ -f "my_resume.json" ]; then
    echo "📋 Loading your resume..."
    docker compose exec -T api python - << 'PYTHON'
import json
from sqlmodel import Session
from app.db import engine, Profile
from app.core.config import settings

# Load resume
with open("my_resume.json") as f:
    profile_data = json.load(f)

constraints = profile_data.pop("constraints", {})

with Session(engine) as session:
    profile = session.get(Profile, settings.SLACK_USER_ID)
    if profile:
        profile.resume_facts_json = profile_data
        profile.constraints_json = constraints
        print("✓ Updated existing profile")
    else:
        profile = Profile(
            user_id=settings.SLACK_USER_ID,
            resume_facts_json=profile_data,
            constraints_json=constraints,
        )
        print("✓ Created new profile")
    
    session.add(profile)
    session.commit()
    
    print(f"✓ Profile loaded: {profile_data.get('name')}")
PYTHON
else
    echo "⚠️  No resume loaded - you can upload a PDF at http://localhost:8000"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "🎯 Your job application bot is now running!"
echo ""
echo "📊 Access:"
echo "   • Dashboard: http://localhost:8000"
echo "   • API Docs:  http://localhost:8000/docs"
echo "   • Health:    http://localhost:8000/healthz"
echo ""
echo "📝 Useful commands:"
echo "   • View logs:        docker compose logs -f"
echo "   • Stop services:    docker compose stop"
echo "   • Restart:          docker compose restart"
echo "   • Full reset:       docker compose down -v"
echo ""
echo "🔍 Next steps:"
echo "   1. Open http://localhost:8000 in your browser"
echo "   2. Review pending jobs and click ✓ or ✗"
echo "   3. Enable auto-apply if desired (see README.md)"
echo ""
