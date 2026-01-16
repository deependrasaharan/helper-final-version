# TnC Helper - Deployment Guide

## Overview
This document provides step-by-step instructions for deploying TnC Helper to Railway.app.

---

## Prerequisites

1. **GitHub Account** - For repository hosting
2. **Railway Account** - Sign up at [railway.app](https://railway.app)
3. **API Keys:**
   - OpenAI API Key
   - Supabase URL & Key
   - AssemblyAI API Key

---

## Deployment Files

### 1. Procfile
Tells Railway how to start the application.

```
web: gunicorn "app:create_app()"
```

### 2. runtime.txt
Specifies Python version.

```
python-3.11.6
```

### 3. requirements.txt
Python dependencies.

```
flask>=3.0.0
werkzeug>=3.0.0
gunicorn>=21.0.0
openai>=1.0.0
assemblyai>=0.20.0
requests>=2.31.0
pandas>=2.0.0
openpyxl>=3.1.0
python-dotenv>=1.0.0
pydantic>=2.0.0
```

### 4. .gitignore
Files excluded from repository.

```
.env
venv/
__pycache__/
uploads/*
!uploads/.gitkeep
*.xlsx
*.pdf
```

---

## Step 1: Prepare Repository

```bash
# Navigate to project directory
cd c:\Users\focus\Desktop\helper-final-version

# Initialize git repository
git init

# Add all files
git add .

# Create initial commit
git commit -m "Initial commit - TnC Helper"
```

---

## Step 2: Push to GitHub

1. **Create GitHub Repository:**
   - Go to [github.com](https://github.com)
   - Click "+" → "New repository"
   - Name: `tnc-helper`
   - Visibility: Private (recommended)
   - Don't initialize with README

2. **Push Code:**
```bash
git remote add origin https://github.com/YOUR_USERNAME/tnc-helper.git
git branch -M main
git push -u origin main
```

---

## Step 3: Deploy on Railway

### 3.1 Connect Repository
1. Go to [railway.app](https://railway.app)
2. Click "Login" → Sign in with GitHub
3. Click "New Project"
4. Select "Deploy from GitHub repo"
5. Find and select `tnc-helper`
6. Click "Deploy Now"

### 3.2 Configure Environment Variables

Navigate to your service → **Variables** tab → Add the following:

| Variable | Value |
|----------|-------|
| `OPENAI_API_KEY` | `sk-proj-xxx...` |
| `SUPABASE_URL` | `https://xxx.supabase.co` |
| `SUPABASE_KEY` | `sb_xxx...` |
| `ASSEMBLYAI_API_KEY` | `xxx...` |
| `SESSION_SECRET` | Random secure string |
| `FLASK_ENV` | `production` |

### 3.3 Generate Domain
1. Go to **Settings** tab
2. Scroll to **Networking**
3. Click "Generate Domain"
4. Your app will be available at: `https://your-app.up.railway.app`

---

## Step 4: Verify Deployment

### Check Build Logs
1. Go to **Deployments** tab
2. Click on latest deployment
3. Check logs for errors

### Test Health Endpoint
```bash
curl https://your-app.up.railway.app/health
```

Expected response:
```json
{
  "status": "healthy",
  "agents": {
    "plagiarism_analysis": true,
    "report_generator": true,
    "storage": true,
    "script_generator": true,
    "call_analysis": true
  }
}
```

---

## Supabase Database Setup

### 1. Create Table

```sql
CREATE TABLE hr_contacts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_name TEXT,
    location TEXT,
    hr_name TEXT,
    designation TEXT,
    email TEXT UNIQUE,
    phone TEXT,
    linkedin_url TEXT,
    source_file TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create index for faster lookups
CREATE INDEX idx_hr_contacts_email ON hr_contacts(email);
CREATE INDEX idx_hr_contacts_phone ON hr_contacts(phone);
```

### 2. Enable Row Level Security (Optional)

```sql
ALTER TABLE hr_contacts ENABLE ROW LEVEL SECURITY;

-- Allow all operations for authenticated users
CREATE POLICY "Allow all operations" ON hr_contacts
    FOR ALL
    USING (true)
    WITH CHECK (true);
```

---

## Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| "No module named 'gunicorn'" | Add `gunicorn>=21.0.0` to requirements.txt |
| "Application failed to start" | Check Procfile format |
| "OpenAI API error" | Verify OPENAI_API_KEY is set |
| "Supabase connection failed" | Check SUPABASE_URL and SUPABASE_KEY |
| "File too large" | Railway has 100MB limit by default |

### Viewing Logs

```bash
# Railway CLI (optional)
railway logs
```

Or use the Railway dashboard → Deployments → Logs

---

## Auto-Deploy

Railway automatically deploys when you push to GitHub:

```bash
# Make changes
git add .
git commit -m "Update feature"
git push origin main
# Railway will automatically rebuild and deploy
```

---

## Cost Considerations

### Railway Free Tier
- $5 free credit/month
- 500 hours execution time
- Suitable for development/demo

### Railway Pro
- $5/month + usage
- No execution limits
- Better for production

### External API Costs

| Service | Pricing |
|---------|---------|
| OpenAI GPT-4o | ~$2.50/1M input tokens |
| AssemblyAI | $0.37/hour audio |
| Supabase | Free tier: 500MB database |

---

## Security Checklist

- [ ] Never commit `.env` file
- [ ] Use strong SESSION_SECRET
- [ ] Keep API keys in Railway environment variables
- [ ] Use HTTPS (Railway provides by default)
- [ ] Consider adding authentication for production

---

## Production Recommendations

1. **Use Redis for session storage** (instead of in-memory cache)
2. **Add rate limiting** to prevent API abuse
3. **Implement user authentication**
4. **Set up monitoring** (Railway provides basic metrics)
5. **Configure backups** for Supabase database
