# TnC Helper - Features & Functionality

## Overview
This document provides a detailed breakdown of all features available in the TnC Helper application.

---

## Feature 1: Plagiarism Detection & Analysis

### Description
Upload multiple Excel/CSV files containing HR contact information and detect duplicates across files.

### How It Works

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Upload    │───►│   Parse     │───►│   Detect    │───►│  AI Agent   │
│   Files     │    │   Records   │    │   Matches   │    │  Analysis   │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
```

### Detection Algorithm

The plagiarism detector uses a **weighted scoring system**:

```python
PLAGIARISM_WEIGHTS = {
    'phone': 0.35,      # Phone number match is critical
    'email': 0.35,      # Email match is critical
    'hr_name': 0.30,    # HR name match is important
}

PLAGIARISM_THRESHOLD = 0.5  # 50% match score triggers flag
```

### Match Types

| Match Type | Description | Weight |
|------------|-------------|--------|
| Phone Match | Same phone number (normalized) | 35% |
| Email Match | Same email address | 35% |
| Name Match | Similar HR name (fuzzy) | 30% |
| Combined | Multiple fields match | Sum |

### File Processing

```python
class FileProcessor:
    """Service for processing Excel/CSV files containing HR data."""
    
    # Automatic column detection patterns
    COLUMN_PATTERNS = {
        'company_name': ['company', 'organization', 'org', 'firm'],
        'location': ['location', 'city', 'place', 'address'],
        'hr_name': ['hr name', 'name', 'contact person', 'recruiter'],
        'designation': ['designation', 'title', 'position', 'role'],
        'email': ['email', 'e-mail', 'mail', 'email id'],
        'phone': ['phone', 'mobile', 'contact', 'number'],
        'linkedin_url': ['linkedin', 'profile', 'url']
    }
    
    def _normalize_phone(self, phone: Any) -> str:
        """Normalize phone by removing non-digits."""
        if pd.isna(phone):
            return ""
        return re.sub(r'\D', '', str(phone))
```

### Severity Levels

| Level | Criteria | Action |
|-------|----------|--------|
| **Critical** | Phone + Email + Name match | Immediate review |
| **High** | Phone + Email match | Review required |
| **Medium** | Single critical field match | Monitor |
| **Low** | Name-only matches | Informational |

### API Endpoint

```python
@app.route('/upload', methods=['POST'])
def upload_files():
    """Handle file uploads and initiate plagiarism check."""
    files = request.files.getlist('files[]')
    
    # Process files
    parsed_files = file_processor.process_multiple_files(file_paths)
    
    # Detect plagiarism
    report = plagiarism_detector.detect_plagiarism(parsed_files)
    
    # Agent 1: Analyze patterns
    analysis_response = app.analysis_agent.execute(report)
    
    # Agent 2: Generate report
    report_response = app.report_agent.execute(report, analysis_response.data)
```

---

## Feature 2: HR Database Management

### Description
Store unique HR contacts in a centralized Supabase database with deduplication.

### Database Schema

```sql
CREATE TABLE hr_contacts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_name TEXT,
    location TEXT,
    hr_name TEXT,
    designation TEXT,
    email TEXT,
    phone TEXT,
    linkedin_url TEXT,
    source_file TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);
```

### Storage Agent Workflow

```python
def execute(self, parsed_files, plagiarism_report=None):
    # Step 1: Extract all records
    all_records = self._extract_all_records(parsed_files)
    
    # Step 2: AI-powered deduplication
    unique_records = self._identify_unique_records(all_records, plagiarism_report)
    
    # Step 3: Store in Supabase
    storage_result = self._store_in_supabase(unique_records)
    
    return AgentResponse(
        success=True,
        data={
            'total_records': len(all_records),
            'unique_records': len(unique_records),
            'stored_records': storage_result['stored_count']
        }
    )
```

### API Endpoints

```python
# View all records
@app.route('/database')
def view_database():
    records = app.storage_agent.get_all_records()
    return render_template('database.html', records=records)

# Save to database (triggered via button)
@app.route('/api/save-to-database/<session_id>', methods=['POST'])
def save_to_database(session_id):
    storage_response = app.storage_agent.execute(parsed_files, report.to_dict())
    return jsonify({
        'success': True,
        'newly_added': storage_response.data.get('stored_records'),
        'already_existed': storage_response.data.get('skipped_duplicates')
    })
```

---

## Feature 3: Personalized Script Generation

### Description
Generate customized calling scripts for HR outreach based on company and HR contact details.

### Script Components

| Component | Description |
|-----------|-------------|
| Greeting | Gender-aware salutation (Sir/Ma'am) |
| Introduction | College and caller introduction |
| Pitch | Company-specific talking points |
| Closing | Call-to-action with follow-up |

### Gender Detection

```python
FEMALE_NAMES = {
    'priya', 'neha', 'pooja', 'anjali', 'divya', 'sneha', 'kavita', 
    'sunita', 'meena', 'rekha', 'suman', 'geeta', 'anita', 'shweta',
    'sakshi', 'khushi', 'aishwarya', 'shruti', 'aditi', 'deepika', ...
}

MALE_NAMES = {
    'rahul', 'amit', 'vijay', 'raj', 'sunil', 'anil', 'rajesh',
    'suresh', 'mukesh', 'rakesh', 'dinesh', 'mahesh', 'ramesh', ...
}

def _detect_gender(self, name: str) -> str:
    first_name = name.strip().split()[0].lower()
    
    if first_name in FEMALE_NAMES:
        return 'female'
    if first_name in MALE_NAMES:
        return 'male'
    
    # Check for suffix clues
    last_name = name.strip().split()[-1].lower()
    if last_name == 'kaur' or last_name == 'kumari':
        return 'female'
    
    return 'unknown'
```

### API Endpoint

```python
@app.route('/api/generate-script', methods=['POST'])
def generate_script():
    data = request.get_json()
    company_id = data['company_id']
    
    # Find the company record
    hr_contact = find_record_by_id(company_id)
    
    # Generate script using Agent 4
    script_response = app.script_agent.execute(hr_contact, college_short_name="CCET")
    
    return jsonify({
        'success': True,
        'data': script_response.data
    })
```

### Sample Output

```json
{
  "greeting": "Good morning, Ma'am. Am I speaking with Ms. Priya Sharma from TCS?",
  "introduction": "This is Ravi from the Training & Placement Cell of CCET, Chandigarh.",
  "pitch": "CCET has been producing excellent engineering graduates for over 20 years. Our students have strong foundations in programming, data structures, and modern technologies. Last year, we had a 95% placement rate with top companies like Infosys, Wipro, and HCL visiting our campus.",
  "closing": "Would it be possible to schedule a brief call to discuss our upcoming placement drive? I can share our student profiles and placement brochure.",
  "talking_points": [
    "95% placement rate",
    "Strong coding culture with CodeChef and HackerRank",
    "Industry-aligned curriculum",
    "Active placement cell support"
  ]
}
```

---

## Feature 4: Call Recording Analysis

### Description
Upload call recordings for AI-powered analysis and feedback on communication skills.

### Workflow

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Upload    │───►│  AssemblyAI │───►│  Speaker    │───►│   GPT-4o    │
│   Audio     │    │ Transcribe  │    │ Diarization │    │  Analysis   │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
```

### Supported Audio Formats

```python
ALLOWED_AUDIO_EXTENSIONS = {'mp4', 'mp3', 'wav', 'm4a', 'webm', 'ogg', 'flac'}
```

### Transcription with Speaker Diarization

```python
def _transcribe_audio(self, audio_file_path: str) -> Dict:
    """Transcribe audio with speaker identification."""
    config = aai.TranscriptionConfig(speaker_labels=True)
    transcriber = aai.Transcriber()
    transcript = transcriber.transcribe(audio_file_path, config=config)
    
    utterances = []
    for utt in transcript.utterances:
        utterances.append({
            'speaker': f"Speaker {utt.speaker}",
            'text': utt.text,
            'start': utt.start,
            'end': utt.end
        })
    
    return {
        'transcript': transcript.text,
        'utterances': utterances,
        'duration': transcript.audio_duration,
        'speaker_count': len(set(u.speaker for u in transcript.utterances))
    }
```

### Analysis Metrics

| Metric | Description | Scale |
|--------|-------------|-------|
| Overall Rating | Combined score | 1-10 |
| Communication | Clarity and articulation | 1-10 |
| Persuasion | Convincing ability | 1-10 |
| Professionalism | Tone and manner | 1-10 |
| Confidence | Self-assurance | 1-10 |
| Objection Handling | Response to pushback | 1-10 |

### API Endpoint

```python
@app.route('/api/analyze-call', methods=['POST'])
def api_analyze_call():
    audio_file = request.files['audio_file']
    context = request.form.get('context', '')
    
    # Save file temporarily
    filepath = save_temp_file(audio_file)
    
    # Analyze using Agent 5
    analysis_response = app.call_analysis_agent.execute(filepath, context=context)
    
    return jsonify({
        'success': True,
        'data': analysis_response.data
    })
```

### Sample Output

```json
{
  "overall_rating": 7.5,
  "outcome": "Positive - HR showed interest",
  "strengths": [
    "Clear and professional introduction",
    "Good rapport building at the start",
    "Mentioned specific placement statistics"
  ],
  "improvements": [
    "Could handle the 'budget constraints' objection better",
    "Add more company-specific talking points",
    "Follow up with email details quicker"
  ],
  "skills": {
    "communication": 8,
    "persuasion": 7,
    "professionalism": 9,
    "confidence": 7,
    "objection_handling": 6
  },
  "summary": "Overall a good call with positive reception. The caller established rapport well and presented college strengths. Room for improvement in handling objections about budget and timing."
}
```

---

## Feature 5: Results Export

### Description
Export analysis results as JSON for record-keeping.

### API Endpoint

```python
@app.route('/api/export/<session_id>')
def export_results(session_id):
    cached_data = app.analysis_cache[session_id]
    
    export_data = {
        'timestamp': cached_data['timestamp'],
        'agents_used': cached_data.get('agents_used', []),
        'detection_report': report.to_dict(),
        'analysis_agent_output': analysis_response.to_dict(),
        'report_agent_output': report_response.to_dict()
    }
    
    return jsonify(export_data)
```

---

## Feature 6: Health Check API

### Description
Monitor application and agent health status.

### Endpoint

```python
@app.route('/health')
def health_check():
    return jsonify({
        'status': 'healthy',
        'agents': {
            'plagiarism_analysis': app.analysis_agent.is_configured(),
            'report_generator': app.report_agent.is_configured(),
            'storage': app.storage_agent.is_configured(),
            'script_generator': app.script_agent.is_configured(),
            'call_analysis': app.call_analysis_agent.is_configured()
        },
        'timestamp': datetime.now().isoformat()
    })
```

### Sample Response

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
  "timestamp": "2026-01-16T10:30:00"
}
```

---

## Feature 7: Agent Listing API

### Description
List all available AI agents and their configuration status.

### Endpoint

```python
@app.route('/api/agents')
def list_agents():
    agent_info = []
    for key, agent in app.agents.items():
        agent_info.append({
            'id': key,
            'name': agent.name,
            'description': agent.description,
            'configured': agent.is_configured()
        })
    return jsonify({'agents': agent_info})
```

---

## Feature Summary Table

| # | Feature | Route | AI Agent | External API |
|---|---------|-------|----------|--------------|
| 1 | Plagiarism Detection | `/upload` | Agent 1 + 2 | OpenAI |
| 2 | Database Management | `/database` | Agent 3 | Supabase |
| 3 | Script Generation | `/call-company` | Agent 4 | OpenAI |
| 4 | Call Analysis | `/analyze-call` | Agent 5 | AssemblyAI + OpenAI |
| 5 | Results Export | `/api/export/<id>` | None | None |
| 6 | Health Check | `/health` | None | None |
| 7 | Agent Listing | `/api/agents` | None | None |
