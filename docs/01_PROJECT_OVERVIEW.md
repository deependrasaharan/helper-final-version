# TnC Helper - Project Overview

## Project Title
**TnC Helper: AI-Powered HR Contact Management & Plagiarism Detection System**

## Project Description
TnC Helper is a sophisticated Flask-based web application designed for college placement cells to manage HR contacts efficiently. It uses a **Multi-Agent AI Architecture** with 5 specialized AI agents powered by OpenAI's GPT-4o model to automate plagiarism detection, report generation, database management, script generation, and call analysis.

## Problem Statement
College placement cells face several challenges:
1. **Duplicate HR Contacts**: Multiple students submit the same HR contact information, leading to embarrassment when companies receive multiple calls
2. **Manual Verification**: Checking for duplicates manually is time-consuming and error-prone
3. **Inconsistent Outreach**: Different students use varying approaches when calling companies
4. **No Feedback Loop**: Students don't receive coaching on their calling skills

## Solution
TnC Helper addresses these challenges through:
1. **Automated Plagiarism Detection**: Analyzes uploaded Excel/CSV files to detect duplicate HR contacts
2. **AI-Powered Analysis**: Uses GPT-4o to identify patterns and assess severity
3. **Centralized Database**: Stores unique HR contacts in Supabase cloud database
4. **Script Generation**: Creates personalized calling scripts for each HR contact
5. **Call Analysis**: Transcribes and analyzes call recordings to provide feedback

## Key Features

### 1. Plagiarism Detection
- Upload 2-10 Excel/CSV files containing HR contact data
- Automatic column mapping (company, location, HR name, email, phone)
- Detection based on phone number, email, and HR name matches
- Severity assessment (Low, Medium, High, Critical)

### 2. AI-Powered Analysis (Multi-Agent System)
- 5 specialized AI agents working in pipeline
- Pattern identification across files
- Comprehensive report generation
- Evidence strength assessment

### 3. HR Database Management
- Cloud-based storage in Supabase PostgreSQL
- Deduplication before storage
- Search and filter capabilities
- Real-time count tracking

### 4. Script Generation
- Personalized calling scripts for each HR contact
- Gender detection for proper salutations
- Company-specific talking points
- College highlights integration

### 5. Call Recording Analysis
- Upload call recordings (MP3, WAV, MP4, etc.)
- Automatic transcription with speaker diarization
- AI-powered feedback on communication skills
- Improvement suggestions

## Technology Stack

| Component | Technology |
|-----------|------------|
| Backend Framework | Flask 3.x (Python 3.11+) |
| AI/LLM | OpenAI GPT-4o |
| Speech-to-Text | AssemblyAI |
| Database | Supabase (PostgreSQL) |
| Frontend | Bootstrap 5, JavaScript |
| Data Processing | Pandas, OpenPyXL |
| Production Server | Gunicorn |
| Hosting | Railway.app |

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        TnC Helper Application                        │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐ │
│  │   Web Interface │    │  Flask Backend  │    │   AI Agents     │ │
│  │   (Bootstrap 5) │◄──►│   (Routes/API)  │◄──►│   (GPT-4o)      │ │
│  └─────────────────┘    └─────────────────┘    └─────────────────┘ │
│                                │                        │           │
│                                ▼                        ▼           │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐ │
│  │  File Processor │    │   Plagiarism    │    │   AssemblyAI    │ │
│  │  (Pandas/Excel) │    │   Detector      │    │  (Transcription)│ │
│  └─────────────────┘    └─────────────────┘    └─────────────────┘ │
│                                │                                    │
│                                ▼                                    │
│                     ┌─────────────────┐                            │
│                     │    Supabase     │                            │
│                     │   (PostgreSQL)  │                            │
│                     └─────────────────┘                            │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

## Multi-Agent Pipeline Flow

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Upload    │    │   Parse     │    │  Detect     │
│   Files     │───►│   Excel/CSV │───►│  Plagiarism │
└─────────────┘    └─────────────┘    └─────────────┘
                                              │
                                              ▼
┌─────────────────────────────────────────────────────┐
│              MULTI-AGENT AI PIPELINE                 │
├─────────────────────────────────────────────────────┤
│                                                      │
│  Agent 1: Plagiarism Analysis ──► Agent 2: Report  │
│           (Pattern Detection)      (Verdict Gen)    │
│                                                      │
│  Agent 3: Storage ──► Agent 4: Script Generator    │
│         (DB Save)       (Calling Scripts)           │
│                                                      │
│  Agent 5: Call Analysis                             │
│         (Feedback & Coaching)                        │
│                                                      │
└─────────────────────────────────────────────────────┘
```

## Project Statistics

| Metric | Value |
|--------|-------|
| Total Python Files | 12+ |
| Total HTML Templates | 7 |
| AI Agents | 5 |
| API Endpoints | 10+ |
| Lines of Code | ~4000+ |

## Use Case Scenarios

### Scenario 1: Plagiarism Detection
1. TPO uploads 5 Excel files from different students
2. System parses and extracts HR contact records
3. Plagiarism detector identifies matching phone/email/names
4. AI agents analyze patterns and generate detailed report
5. Unique entries are saved to central database

### Scenario 2: Company Outreach
1. User browses HR database
2. Selects a company to call
3. System generates personalized calling script
4. Script includes college highlights and talking points

### Scenario 3: Call Coaching
1. Student uploads call recording
2. AssemblyAI transcribes with speaker identification
3. GPT-4o analyzes conversation quality
4. System provides actionable improvement tips

## Authors
- Developed for CCET Placement Cell
- Powered by OpenAI GPT-4o

## License
Proprietary - Internal Use Only
