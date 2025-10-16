# 🔑 Get Your Gemini API Key

Your system needs a valid Gemini API key to:
1. **Parse resumes** - Extract structured data from your PDF
2. **Rank jobs** - Score job fit based on your profile
3. **Auto-apply** - Use Gemini Computer Use to fill applications

## 📝 Steps to Get API Key

### 1. Go to Google AI Studio
Visit: https://aistudio.google.com/apikey

### 2. Sign in with Google Account
Use your Google account (Gmail)

### 3. Create API Key
- Click "Get API key" or "Create API key"
- Select a project (or create new one)
- Copy the API key (starts with `AIza...`)

### 4. Update Your .env File

```bash
# Open the .env file
nano .env

# Find this line:
GEMINI_API_KEY=your-gemini-api-key

# Replace with your actual key:
GEMINI_API_KEY=AIzaSy... (your actual key)

# Save and exit (Ctrl+X, then Y, then Enter)
```

**OR** use this one-liner:
```bash
# Replace YOUR_ACTUAL_KEY with your key
echo "GEMINI_API_KEY=YOUR_ACTUAL_KEY" > .env.temp
cat .env | grep -v GEMINI_API_KEY >> .env.temp
mv .env.temp .env
```

### 5. Restart Services

```bash
# Restart to load new API key
docker compose restart api worker
```

### 6. Test It

```bash
# Open browser
http://localhost:8000

# Upload your resume PDF
# Should work now!
```

## 🆓 Free Tier Limits

Google's Gemini API has a generous free tier:
- **15 requests per minute**
- **1,500 requests per day**
- **1 million tokens per day**

This is more than enough for:
- Parsing resumes
- Ranking hundreds of jobs
- Running multiple application sessions

## 🔒 Security Note

**Never commit your API key to git!**

The `.env` file is already in `.gitignore`, but double-check:
```bash
# Verify .env is ignored
git status
# Should NOT show .env file
```

## ✅ Verify It Works

After updating and restarting:

```bash
# Check API logs
docker compose logs api --tail=20

# Should NOT see "API_KEY_INVALID" errors
```

## 🐛 Troubleshooting

**Still getting "API key not valid"?**
1. Make sure you copied the entire key (starts with `AIza`)
2. No spaces before/after the key in .env
3. Restart services: `docker compose restart api worker`
4. Check logs: `docker compose logs api`

**Key not working?**
- Wait a minute (new keys take time to activate)
- Verify at: https://aistudio.google.com/apikey
- Try creating a new key

**Rate limit errors?**
- Free tier: 15 req/min
- Upgrade to paid tier for higher limits
- Add delays between uploads

## 💡 Alternative: Use Environment Variable

If you don't want to edit .env:
```bash
export GEMINI_API_KEY="AIzaSy..."
docker compose up -d
```

But the .env file method is recommended!

---

**Quick Command:**
```bash
# Edit .env, restart, and check logs
nano .env && docker compose restart api worker && docker compose logs api --tail=10
```
