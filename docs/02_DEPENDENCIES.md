# TnC Helper - Dependencies & Technology Stack

## Overview
This document details all dependencies, libraries, and technologies used in the TnC Helper project.

---

## 1. Core Dependencies (requirements.txt)

```python
# Web Framework
flask>=3.0.0              # Core web framework for routing and request handling
werkzeug>=3.0.0           # WSGI utilities (bundled with Flask)
gunicorn>=21.0.0          # Production WSGI HTTP server

# OpenAI API
openai>=1.0.0             # Official OpenAI Python client for GPT-4o

# AssemblyAI for call transcription
assemblyai>=0.20.0        # Speech-to-text API with speaker diarization

# HTTP requests (for Supabase REST API)
requests>=2.31.0          # HTTP library for Supabase API calls

# Data Processing
pandas>=2.0.0             # DataFrame operations for Excel/CSV processing
openpyxl>=3.1.0           # Excel file (.xlsx) read/write support

# Configuration
python-dotenv>=1.0.0      # Load environment variables from .env file

# Type checking (optional, for development)
pydantic>=2.0.0           # Data validation and settings management
```

---

## 2. Dependency Details

### 2.1 Flask (Web Framework)
**Version:** 3.x  
**Purpose:** Core web application framework

```python
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session

def create_app(config_class=None):
    """Application factory function."""
    app = Flask(__name__)
    app.config.from_object(config_class)
    return app
```

**Key Features Used:**
- Application factory pattern
- Jinja2 templating
- Request/Response handling
- Session management
- Flash messages

### 2.2 OpenAI (AI/LLM Integration)
**Version:** 1.0+  
**Purpose:** Powers all 5 AI agents with GPT-4o

```python
from openai import OpenAI

class BaseAgent:
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self.client = OpenAI(api_key=api_key)
        self.model = model
    
    def _call_openai(self, user_prompt: str, system_prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens
        )
        return response.choices[0].message.content
```

**Configuration:**
- Model: `gpt-4o` (default) or `gpt-4o-mini`
- Temperature: Varies by agent (0.1 to 0.7)
- Max Tokens: 2000-4000 per agent

### 2.3 AssemblyAI (Speech-to-Text)
**Version:** 0.20+  
**Purpose:** Call recording transcription with speaker diarization

```python
import assemblyai as aai

# Configure API key
aai.settings.api_key = os.getenv('ASSEMBLYAI_API_KEY')

# Transcribe with speaker diarization
config = aai.TranscriptionConfig(speaker_labels=True)
transcriber = aai.Transcriber()
transcript = transcriber.transcribe(audio_file_path, config=config)

# Access utterances (speaker-separated segments)
for utterance in transcript.utterances:
    print(f"Speaker {utterance.speaker}: {utterance.text}")
```

**Features Used:**
- Audio file upload
- Automatic language detection
- Speaker diarization (identifies different speakers)
- Timestamp extraction

### 2.4 Pandas (Data Processing)
**Version:** 2.0+  
**Purpose:** Excel/CSV file parsing and data manipulation

```python
import pandas as pd

class FileProcessor:
    def process_file(self, filepath: str) -> pd.DataFrame:
        if filepath.endswith('.csv'):
            df = pd.read_csv(filepath)
        else:  # Excel files
            df = pd.read_excel(filepath)
        
        # Clean and normalize data
        df = df.fillna('')
        return df
    
    def _normalize_phone(self, phone: Any) -> str:
        """Normalize phone number by removing non-digit characters."""
        if pd.isna(phone):
            return ""
        return re.sub(r'\D', '', str(phone))
```

**Features Used:**
- `read_csv()` / `read_excel()` for file parsing
- DataFrame operations
- Data cleaning and normalization
- Iterrows for record extraction

### 2.5 OpenPyXL (Excel Support)
**Version:** 3.1+  
**Purpose:** Backend engine for reading .xlsx files

```python
# Used implicitly by Pandas for Excel files
df = pd.read_excel('file.xlsx', engine='openpyxl')
```

### 2.6 Requests (HTTP Client)
**Version:** 2.31+  
**Purpose:** Supabase REST API communication

```python
import httpx  # Used instead of requests for async support

class StorageAgent:
    def _make_supabase_request(self, method: str, endpoint: str, data=None):
        headers = {
            'apikey': self.supabase_key,
            'Authorization': f'Bearer {self.supabase_key}',
            'Content-Type': 'application/json',
            'Prefer': 'return=representation'
        }
        url = f"{self.supabase_url}/rest/v1/{endpoint}"
        
        with httpx.Client() as client:
            if method == 'GET':
                response = client.get(url, headers=headers)
            elif method == 'POST':
                response = client.post(url, headers=headers, json=data)
        
        return response.json()
```

### 2.7 Python-dotenv (Configuration)
**Version:** 1.0+  
**Purpose:** Load environment variables from .env file

```python
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    SUPABASE_URL = os.getenv('SUPABASE_URL')
    SUPABASE_KEY = os.getenv('SUPABASE_KEY')
    ASSEMBLYAI_API_KEY = os.getenv('ASSEMBLYAI_API_KEY')
```

---

## 3. Frontend Dependencies

### 3.1 Bootstrap 5 (CSS Framework)
**Source:** CDN  
**Purpose:** Responsive UI components and styling

```html
<!-- Bootstrap 5 CSS -->
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">

<!-- Bootstrap Icons -->
<link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css" rel="stylesheet">

<!-- Bootstrap 5 JS -->
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
```

### 3.2 Inter Font (Typography)
**Source:** Google Fonts  
**Purpose:** Modern, clean typography

```html
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
```

---

## 4. External APIs

### 4.1 OpenAI API
- **Endpoint:** https://api.openai.com/v1/chat/completions
- **Model:** GPT-4o
- **Authentication:** API Key (Bearer token)
- **Rate Limits:** Based on tier

### 4.2 AssemblyAI API
- **Endpoint:** https://api.assemblyai.com/v2/
- **Features:** Transcription, Speaker Diarization
- **Authentication:** API Key
- **Supported Formats:** MP3, WAV, MP4, M4A, WebM, OGG, FLAC

### 4.3 Supabase REST API
- **Endpoint:** https://[project-ref].supabase.co/rest/v1/
- **Database:** PostgreSQL
- **Authentication:** API Key (anon/service role)
- **Features:** CRUD operations, Real-time

---

## 5. Development Dependencies

### 5.1 Type Checking
```python
# Pydantic for data validation
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
```

### 5.2 Standard Library
```python
import os          # File system operations
import uuid        # Unique session IDs
import shutil      # Directory cleanup
import json        # JSON parsing
import re          # Regular expressions
from datetime import datetime
from abc import ABC, abstractmethod
from collections import defaultdict
```

---

## 6. Production Dependencies

### 6.1 Gunicorn (WSGI Server)
```bash
# Procfile for Railway deployment
web: gunicorn "app:create_app()"
```

### 6.2 Runtime Configuration
```
# runtime.txt
python-3.11.6
```

---

## 7. Environment Variables Required

| Variable | Purpose | Example |
|----------|---------|---------|
| `OPENAI_API_KEY` | OpenAI API authentication | `sk-proj-xxx...` |
| `SUPABASE_URL` | Supabase project URL | `https://xxx.supabase.co` |
| `SUPABASE_KEY` | Supabase API key | `sb_xxx...` |
| `ASSEMBLYAI_API_KEY` | AssemblyAI authentication | `abc123...` |
| `SESSION_SECRET` | Flask session encryption | Random string |
| `FLASK_ENV` | Environment mode | `production` |

---

## 8. Installation Commands

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows)
.\venv\Scripts\activate

# Install all dependencies
pip install -r requirements.txt

# Run development server
python app.py

# Run production server
gunicorn "app:create_app()"
```
