# TnC Helper - API Reference

## Overview
This document provides a complete reference for all API endpoints in the TnC Helper application.

---

## Base URL

**Development:** `http://localhost:5000`  
**Production:** `https://your-app.up.railway.app`

---

## Authentication

Currently, the API does not require authentication. All endpoints are publicly accessible.

---

## Endpoints

### 1. Home Page

**Endpoint:** `GET /`

**Description:** Renders the home page with file upload form.

**Response:** HTML page

---

### 2. Upload Files for Plagiarism Check

**Endpoint:** `POST /upload`

**Description:** Upload multiple Excel/CSV files for plagiarism detection.

**Request:**
- Content-Type: `multipart/form-data`

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `files[]` | File | Yes | 2-10 Excel/CSV files |

**Response:** Redirects to `/results/<session_id>`

**Example (JavaScript):**
```javascript
const formData = new FormData();
for (const file of files) {
    formData.append('files[]', file);
}

fetch('/upload', {
    method: 'POST',
    body: formData
})
.then(response => response.redirect)
.then(url => window.location.href = url);
```

**Error Responses:**
| Code | Reason |
|------|--------|
| 400 | No files uploaded |
| 400 | Less than 2 files |
| 400 | More than 10 files |
| 400 | Invalid file format |

---

### 3. View Results

**Endpoint:** `GET /results/<session_id>`

**Description:** Display plagiarism analysis results.

**Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | String (UUID) | Analysis session ID |

**Response:** HTML page with:
- Verdict (PLAGIARISM DETECTED / NO PLAGIARISM)
- Match percentage
- File-by-file breakdown
- AI-generated summary

---

### 4. Export Results as JSON

**Endpoint:** `GET /api/export/<session_id>`

**Description:** Export analysis results as JSON.

**Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | String (UUID) | Analysis session ID |

**Response:**
```json
{
  "timestamp": "2026-01-16T10:30:00.000000",
  "agents_used": [
    "Plagiarism Analysis Agent",
    "Report Generator Agent"
  ],
  "detection_report": {
    "matches": [...],
    "file_summaries": [...],
    "total_files": 5,
    "total_records_analyzed": 150,
    "total_matches_found": 12,
    "critical_matches": 3,
    "severity": "high"
  },
  "analysis_agent_output": {
    "success": true,
    "data": {
      "severity": "high",
      "patterns": [...],
      "insights": [...]
    }
  },
  "report_agent_output": {
    "success": true,
    "data": {
      "verdict": "PLAGIARISM DETECTED",
      "confidence": "HIGH",
      "summary": "..."
    }
  }
}
```

**Error Response:**
```json
{
  "error": "Analysis not found"
}
```
Status: `404`

---

### 5. Save to Database

**Endpoint:** `POST /api/save-to-database/<session_id>`

**Description:** Save unique entries from analysis to Supabase database.

**Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | String (UUID) | Analysis session ID |

**Response:**
```json
{
  "success": true,
  "total_records": 150,
  "unique_identified": 120,
  "newly_added": 45,
  "already_existed": 75,
  "total_in_database": 500,
  "errors": []
}
```

**Error Response:**
```json
{
  "success": false,
  "error": "Supabase connection failed"
}
```
Status: `500`

---

### 6. View Database

**Endpoint:** `GET /database`

**Description:** View all HR contacts in the database.

**Response:** HTML page with searchable/filterable table.

---

### 7. Get Database Records (API)

**Endpoint:** `GET /api/database`

**Description:** Get all database records as JSON.

**Response:**
```json
{
  "total_count": 500,
  "records": [
    {
      "id": "uuid-here",
      "company_name": "TCS",
      "location": "Bangalore",
      "hr_name": "Priya Sharma",
      "designation": "HR Manager",
      "email": "priya.sharma@tcs.com",
      "phone": "9876543210",
      "linkedin_url": "https://linkedin.com/in/priya",
      "source_file": "student1.xlsx",
      "created_at": "2026-01-15T14:30:00"
    },
    ...
  ]
}
```

---

### 8. Call Company Page

**Endpoint:** `GET /call-company`

**Description:** View HR contacts and generate calling scripts.

**Response:** HTML page with company cards.

---

### 9. Generate Calling Script

**Endpoint:** `POST /api/generate-script`

**Description:** Generate personalized calling script for an HR contact.

**Request:**
- Content-Type: `application/json`

```json
{
  "company_id": "uuid-of-company"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "formatted_name": "Ms. Priya Sharma",
    "gender": "female",
    "salutation": "Ma'am",
    "company": "TCS",
    "script": {
      "greeting": "Good morning, Ma'am. Am I speaking with Ms. Priya Sharma?",
      "introduction": "This is Ravi from the Training & Placement Cell of CCET, Chandigarh.",
      "pitch": "CCET has been producing excellent engineering graduates...",
      "closing": "Would you be available for a brief discussion this week?",
      "talking_points": [
        "95% placement rate",
        "Strong coding culture",
        "Industry partnerships"
      ]
    }
  }
}
```

**Error Response:**
```json
{
  "success": false,
  "error": "Company not found"
}
```
Status: `404`

---

### 10. Analyze Call Page

**Endpoint:** `GET /analyze-call`

**Description:** Page for uploading call recordings for analysis.

**Response:** HTML page with upload form.

---

### 11. Analyze Call Recording (API)

**Endpoint:** `POST /api/analyze-call`

**Description:** Upload and analyze a call recording.

**Request:**
- Content-Type: `multipart/form-data`

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `audio_file` | File | Yes | Audio/video file (MP3, WAV, MP4, etc.) |
| `context` | String | No | Optional context about the call |

**Response:**
```json
{
  "success": true,
  "data": {
    "transcript": "Full transcript text here...",
    "utterances": [
      {
        "speaker": "Speaker A",
        "text": "Hello, am I speaking with the HR department?",
        "start": 0,
        "end": 3500
      },
      {
        "speaker": "Speaker B",
        "text": "Yes, how can I help you?",
        "start": 3600,
        "end": 5200
      }
    ],
    "duration": 180,
    "speaker_count": 2,
    "analysis": {
      "overall_rating": 7.5,
      "outcome": "Positive",
      "strengths": [
        "Clear introduction",
        "Good rapport building"
      ],
      "improvements": [
        "Handle objections more smoothly",
        "Add specific talking points"
      ],
      "skills": {
        "communication": 8,
        "persuasion": 7,
        "professionalism": 9,
        "confidence": 7,
        "objection_handling": 6
      },
      "summary": "Good call with room for improvement..."
    }
  }
}
```

**Error Responses:**
| Code | Error |
|------|-------|
| 400 | No audio file uploaded |
| 400 | Invalid file type |
| 500 | Transcription failed |

---

### 12. List All Agents

**Endpoint:** `GET /api/agents`

**Description:** List all available AI agents and their status.

**Response:**
```json
{
  "agents": [
    {
      "id": "plagiarism_analysis",
      "name": "Plagiarism Analysis Agent",
      "description": "Analyzes plagiarism detection results to identify patterns, assess severity, and extract key insights.",
      "configured": true
    },
    {
      "id": "report_generator",
      "name": "Report Generator Agent",
      "description": "Generates clear plagiarism verdicts and file similarity breakdowns.",
      "configured": true
    },
    {
      "id": "storage",
      "name": "Storage Agent",
      "description": "Finds unique HR entries and stores them in Supabase",
      "configured": true
    },
    {
      "id": "script_generator",
      "name": "Script Generator Agent",
      "description": "Generates personalized calling scripts for HR outreach",
      "configured": true
    },
    {
      "id": "call_analysis",
      "name": "Call Analysis Agent",
      "description": "Analyzes call recordings for feedback and improvement suggestions",
      "configured": true
    }
  ]
}
```

---

### 13. Health Check

**Endpoint:** `GET /health`

**Description:** Check application and agent health.

**Response:**
```json
{
  "status": "healthy",
  "agents": {
    "plagiarism_analysis": true,
    "report_generator": true,
    "storage": true,
    "script_generator": true,
    "call_analysis": true
  },
  "timestamp": "2026-01-16T10:30:00.000000"
}
```

---

## Error Handling

### Standard Error Response Format

```json
{
  "success": false,
  "error": "Error message description"
}
```

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 400 | Bad Request (validation error) |
| 404 | Resource Not Found |
| 413 | File Too Large (>100MB) |
| 500 | Internal Server Error |

### Error Handler Examples

```python
@app.errorhandler(413)
def too_large(e):
    flash('File too large. Maximum size is 100MB.', 'error')
    return redirect(url_for('index'))

@app.errorhandler(500)
def internal_error(e):
    return render_template('error.html', error=str(e)), 500
```

---

## Rate Limits

The application does not implement rate limiting. However, external APIs have their own limits:

| API | Rate Limit |
|-----|------------|
| OpenAI | Based on tier (typically 10,000 RPM) |
| AssemblyAI | 5 concurrent transcriptions |
| Supabase | 500 requests/minute (free tier) |

---

## File Upload Limits

```python
MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB max file size
ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}
ALLOWED_AUDIO_EXTENSIONS = {'mp4', 'mp3', 'wav', 'm4a', 'webm', 'ogg', 'flac'}
MAX_FILES = 10
MIN_FILES = 2
```
