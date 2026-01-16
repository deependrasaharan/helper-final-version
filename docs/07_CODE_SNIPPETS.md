# TnC Helper - Code Snippets Reference

## Overview
This document contains key code snippets from the project organized by functionality. Use these for your project report.

---

## 1. Application Factory Pattern

### `app.py` - Main Application Entry

```python
"""
HR Plagiarism Checker - Flask Application
Main application factory and routes.

Uses a multi-agent architecture:
- Agent 1: PlagiarismAnalysisAgent - Analyzes detection results
- Agent 2: ReportGeneratorAgent - Generates comprehensive reports
- Agent 3: StorageAgent - Stores unique entries in database
- Agent 4: ScriptGeneratorAgent - Generates personalized calling scripts
- Agent 5: CallAnalysisAgent - Analyzes call recordings for feedback
"""

import os
import uuid
import shutil
from datetime import datetime
from typing import Dict, List, Any

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from werkzeug.utils import secure_filename

from config import get_config
from services.file_processor import FileProcessor
from services.plagiarism_detector import PlagiarismDetector
from agents import PlagiarismAnalysisAgent, ReportGeneratorAgent, CallAnalysisAgent, get_all_agents


def create_app(config_class=None):
    """Application factory function."""
    app = Flask(__name__)
    
    # Load configuration
    if config_class is None:
        config_class = get_config()
    app.config.from_object(config_class)
    
    # Ensure upload folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Initialize services
    file_processor = FileProcessor(allowed_extensions=app.config['ALLOWED_EXTENSIONS'])
    plagiarism_detector = PlagiarismDetector(
        weights=app.config['PLAGIARISM_WEIGHTS'],
        threshold=app.config['PLAGIARISM_THRESHOLD']
    )
    
    # Initialize AI Agents (Multi-Agent Architecture)
    agents = get_all_agents(
        api_key=app.config['OPENAI_API_KEY'],
        model=app.config['OPENAI_MODEL'],
        supabase_url=app.config.get('SUPABASE_URL'),
        supabase_key=app.config.get('SUPABASE_KEY'),
        assemblyai_key=app.config.get('ASSEMBLYAI_API_KEY')
    )
    
    # Store services and agents in app context
    app.file_processor = file_processor
    app.plagiarism_detector = plagiarism_detector
    app.agents = agents
    
    return app


# Create the application instance
app = create_app()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
```

---

## 2. Configuration Management

### `config.py` - Environment-Based Configuration

```python
"""
Application Configuration Module
Contains all configuration settings for the HR Plagiarism Checker application.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Base configuration class."""
    
    # Flask settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'hr-plagiarism-checker-secret-key-2024')
    
    # OpenAI settings
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4o')
    
    # AssemblyAI settings
    ASSEMBLYAI_API_KEY = os.getenv('ASSEMBLYAI_API_KEY')
    
    # Supabase settings
    SUPABASE_URL = os.getenv('SUPABASE_URL')
    SUPABASE_KEY = os.getenv('SUPABASE_KEY')
    
    # File upload settings
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB max file size
    ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}
    ALLOWED_AUDIO_EXTENSIONS = {'mp4', 'mp3', 'wav', 'm4a', 'webm', 'ogg', 'flac'}
    
    # Plagiarism detection settings
    PLAGIARISM_WEIGHTS = {
        'phone': 0.35,      # Phone number match is critical
        'email': 0.35,      # Email match is critical
        'hr_name': 0.30,    # HR name match is important
    }
    PLAGIARISM_THRESHOLD = 0.5


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    TESTING = False


def get_config():
    """Get the current configuration based on environment."""
    env = os.getenv('FLASK_ENV', 'development')
    config_map = {
        'development': Config,
        'production': ProductionConfig,
    }
    return config_map.get(env, Config)
```

---

## 3. Base Agent Architecture

### `agents/base_agent.py` - Abstract Base Class

```python
"""
Base Agent Module
Provides the foundation for all AI agents in the system.
"""

import os
import json
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from openai import OpenAI


@dataclass
class AgentResponse:
    """Standard response format for all agents."""
    success: bool = True
    data: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    agent_name: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'success': self.success,
            'data': self.data,
            'error': self.error,
            'agent_name': self.agent_name
        }


class BaseAgent(ABC):
    """
    Abstract base class for all AI agents.
    Provides common functionality and enforces a consistent interface.
    """
    
    def __init__(
        self, 
        api_key: str = None, 
        model: str = "gpt-4o-mini",
        temperature: float = 0.3,
        max_tokens: int = 2000
    ):
        """Initialize the base agent."""
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.client = None
        
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key)
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the agent's name."""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Return a description of the agent's purpose."""
        pass
    
    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Return the system prompt for this agent."""
        pass
    
    def is_configured(self) -> bool:
        """Check if the agent is properly configured."""
        return self.client is not None and self.api_key is not None
    
    def _call_openai(self, user_prompt: str, system_prompt: str = None) -> Optional[str]:
        """Make a call to OpenAI API."""
        if not self.is_configured():
            return None
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt or self.system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"OpenAI API error: {e}")
            return None
```

---

## 4. Plagiarism Analysis Agent

### `agents/plagiarism_agent.py`

```python
"""
Plagiarism Analysis Agent
AI agent specialized in analyzing plagiarism detection results.
"""

class PlagiarismAnalysisAgent(BaseAgent):
    """
    AI Agent #1: Plagiarism Analysis
    
    Analyzes plagiarism detection results and identifies:
    - Patterns of copying between students
    - High-risk file pairs
    - Severity assessment
    - Key insights from the data
    """
    
    @property
    def name(self) -> str:
        return "Plagiarism Analysis Agent"
    
    @property
    def description(self) -> str:
        return "Analyzes plagiarism detection results to identify patterns, assess severity, and extract key insights."
    
    @property
    def system_prompt(self) -> str:
        return """You are the Plagiarism Analysis Agent, an expert at analyzing plagiarism detection results.

YOUR ANALYSIS SHOULD FOCUS ON:
1. PATTERN IDENTIFICATION - Clusters of files with high overlap
2. SEVERITY ASSESSMENT - Critical/High/Medium/Low based on match types
3. KEY INSIGHTS - Which file pairs are most concerning

Be analytical, objective, and data-driven."""

    def execute(self, report: PlagiarismReport) -> AgentResponse:
        """Analyze the plagiarism report and extract insights."""
        # Prepare data for analysis
        data = self._prepare_data_for_analysis(report)
        
        # Get AI analysis
        user_prompt = f"Analyze this plagiarism detection data:\n{json.dumps(data, indent=2)}"
        ai_response = self._call_openai(user_prompt)
        
        # Parse and return structured response
        return AgentResponse(
            success=True,
            data=self._parse_json_response(ai_response),
            agent_name=self.name
        )
```

---

## 5. Storage Agent with Supabase

### `agents/storage_agent.py`

```python
"""
Storage Agent Module
Agent 3: Finds unique HR entries and stores them in Supabase database.
"""

import httpx
from typing import Dict, List, Any, Optional

class StorageAgent(BaseAgent):
    """
    Agent 3: Storage Agent
    
    Responsibilities:
    - Analyzes all parsed HR records from uploaded files
    - Uses AI to identify truly unique entries (deduplication)
    - Stores unique entries in Supabase database
    """
    
    def __init__(
        self, 
        api_key: Optional[str] = None, 
        model: str = "gpt-4o",
        supabase_url: Optional[str] = None,
        supabase_key: Optional[str] = None
    ):
        super().__init__(api_key=api_key, model=model, temperature=0.1, max_tokens=4000)
        self.supabase_url = supabase_url or os.getenv('SUPABASE_URL')
        self.supabase_key = supabase_key or os.getenv('SUPABASE_KEY')
    
    def _store_in_supabase(self, records: List[Dict]) -> Dict:
        """Store records in Supabase via REST API."""
        headers = {
            'apikey': self.supabase_key,
            'Authorization': f'Bearer {self.supabase_key}',
            'Content-Type': 'application/json',
            'Prefer': 'return=representation'
        }
        url = f"{self.supabase_url}/rest/v1/hr_contacts"
        
        stored_count = 0
        skipped_count = 0
        
        with httpx.Client() as client:
            for record in records:
                # Check if already exists
                check_url = f"{url}?email=eq.{record.get('email', '')}"
                check_response = client.get(check_url, headers=headers)
                
                if check_response.status_code == 200 and len(check_response.json()) > 0:
                    skipped_count += 1
                    continue
                
                # Insert new record
                response = client.post(url, headers=headers, json=record)
                if response.status_code in [200, 201]:
                    stored_count += 1
        
        return {
            'stored_count': stored_count,
            'skipped_count': skipped_count
        }
    
    def get_all_records(self) -> List[Dict]:
        """Fetch all records from Supabase."""
        headers = {
            'apikey': self.supabase_key,
            'Authorization': f'Bearer {self.supabase_key}'
        }
        url = f"{self.supabase_url}/rest/v1/hr_contacts?order=created_at.desc"
        
        with httpx.Client() as client:
            response = client.get(url, headers=headers)
            return response.json() if response.status_code == 200 else []
```

---

## 6. Call Analysis with AssemblyAI

### `agents/call_analysis_agent.py`

```python
"""
Call Analysis Agent Module
Agent 5: Analyzes call recordings using AssemblyAI for transcription and GPT-4o for feedback.
"""

import assemblyai as aai

class CallAnalysisAgent(BaseAgent):
    """
    Agent 5: Call Analysis Agent
    
    Responsibilities:
    - Transcribes call recordings using AssemblyAI
    - Diarizes conversation to identify caller vs HR
    - Analyzes the conversation for improvements
    """
    
    def __init__(self, api_key=None, model="gpt-4o", assemblyai_key=None):
        super().__init__(api_key=api_key, model=model, temperature=0.5, max_tokens=4000)
        self.assemblyai_key = assemblyai_key or os.getenv('ASSEMBLYAI_API_KEY')
        
        if self.assemblyai_key:
            aai.settings.api_key = self.assemblyai_key
    
    def _transcribe_audio(self, audio_file_path: str) -> Dict:
        """Transcribe audio with speaker diarization."""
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
            'success': True,
            'transcript': transcript.text,
            'utterances': utterances,
            'duration': transcript.audio_duration,
            'speaker_count': len(set(u.speaker for u in transcript.utterances))
        }
    
    def _analyze_conversation(self, transcript, utterances, context=None) -> Dict:
        """Use GPT-4o to analyze the conversation."""
        prompt = f"""Analyze this placement coordination call:

TRANSCRIPT:
{transcript}

Provide analysis with:
1. Overall rating (1-10)
2. Outcome (Positive/Neutral/Negative)
3. Top 3 strengths
4. Top 3 improvements needed
5. Skill ratings (communication, persuasion, professionalism, confidence)
6. Brief summary

Return as JSON."""

        response = self._call_openai(prompt)
        return json.loads(response) if response else {}
```

---

## 7. File Processing Service

### `services/file_processor.py`

```python
"""
File Processing Service
Handles reading and parsing Excel/CSV files containing HR data.
"""

import pandas as pd
from dataclasses import dataclass, field
from typing import Dict, List, Any


@dataclass
class HRRecord:
    """Data class representing a single HR record."""
    company_name: str = ""
    location: str = ""
    hr_name: str = ""
    designation: str = ""
    email: str = ""
    phone: str = ""
    linkedin_url: str = ""
    source_file: str = ""
    row_number: int = 0


@dataclass
class ParsedFile:
    """Data class representing a parsed file with HR records."""
    filename: str
    records: List[HRRecord] = field(default_factory=list)
    total_rows: int = 0
    parsing_errors: List[str] = field(default_factory=list)


class FileProcessor:
    """Service for processing Excel/CSV files containing HR data."""
    
    # Column name patterns for automatic detection
    COLUMN_PATTERNS = {
        'company_name': [r'company', r'organization', r'org', r'firm'],
        'location': [r'location', r'city', r'place', r'address'],
        'hr_name': [r'hr\s*name', r'name', r'contact\s*person', r'recruiter'],
        'email': [r'email', r'e-mail', r'mail', r'email\s*id'],
        'phone': [r'phone', r'mobile', r'contact', r'number', r'tel'],
    }
    
    def _normalize_phone(self, phone: Any) -> str:
        """Normalize phone number by removing non-digit characters."""
        if pd.isna(phone) or phone is None:
            return ""
        return re.sub(r'\D', '', str(phone))
    
    def _normalize_email(self, email: Any) -> str:
        """Normalize email to lowercase."""
        if pd.isna(email) or email is None:
            return ""
        return str(email).lower().strip()
    
    def process_file(self, filepath: str, filename: str) -> ParsedFile:
        """Process a single file and extract HR records."""
        parsed_file = ParsedFile(filename=filename)
        
        # Read file based on extension
        if filepath.endswith('.csv'):
            df = pd.read_csv(filepath)
        else:
            df = pd.read_excel(filepath)
        
        parsed_file.total_rows = len(df)
        
        # Map columns automatically
        column_mapping = self._map_columns(df.columns.tolist())
        
        # Extract records
        for idx, row in df.iterrows():
            record = HRRecord(
                company_name=str(row.get(column_mapping.get('company_name', ''), '')),
                hr_name=str(row.get(column_mapping.get('hr_name', ''), '')),
                email=self._normalize_email(row.get(column_mapping.get('email', ''), '')),
                phone=self._normalize_phone(row.get(column_mapping.get('phone', ''), '')),
                source_file=filename,
                row_number=int(idx) + 2
            )
            parsed_file.records.append(record)
        
        return parsed_file
```

---

## 8. Plagiarism Detection Algorithm

### `services/plagiarism_detector.py`

```python
"""
Plagiarism Detection Service
Core logic for detecting plagiarism in HR records across multiple files.
"""

@dataclass
class PlagiarismMatch:
    """Represents a single plagiarism match between records."""
    record1: HRRecord
    record2: HRRecord
    match_type: str  # 'phone', 'email', 'hr_name', 'combined'
    match_score: float  # 0-1 scale
    matched_fields: Dict[str, bool] = field(default_factory=dict)


class PlagiarismDetector:
    """
    Service for detecting plagiarism in HR records.
    
    Plagiarism is detected based on:
    - Phone number matches (35% weight)
    - Email matches (35% weight)
    - HR name matches (30% weight)
    """
    
    def __init__(self, weights: Dict[str, float] = None, threshold: float = 0.5):
        self.weights = weights or {
            'phone': 0.35,
            'email': 0.35,
            'hr_name': 0.30
        }
        self.threshold = threshold
    
    def _calculate_match_score(self, record1: HRRecord, record2: HRRecord) -> tuple:
        """Calculate match score between two records."""
        matched_fields = {}
        score = 0.0
        
        # Phone match
        if record1.phone and record2.phone and record1.phone == record2.phone:
            matched_fields['phone'] = True
            score += self.weights['phone']
        
        # Email match
        if record1.email and record2.email and record1.email == record2.email:
            matched_fields['email'] = True
            score += self.weights['email']
        
        # HR name match (fuzzy)
        if record1.hr_name and record2.hr_name:
            if self._names_match(record1.hr_name, record2.hr_name):
                matched_fields['hr_name'] = True
                score += self.weights['hr_name']
        
        return score, matched_fields
    
    def detect_plagiarism(self, parsed_files: List[ParsedFile]) -> PlagiarismReport:
        """Detect plagiarism across all parsed files."""
        matches = []
        
        # Compare all files pairwise
        for i, file1 in enumerate(parsed_files):
            for file2 in parsed_files[i+1:]:
                # Compare all records between files
                for rec1 in file1.records:
                    for rec2 in file2.records:
                        score, matched_fields = self._calculate_match_score(rec1, rec2)
                        
                        if score >= self.threshold:
                            matches.append(PlagiarismMatch(
                                record1=rec1,
                                record2=rec2,
                                match_score=score,
                                matched_fields=matched_fields,
                                match_type=self._determine_match_type(matched_fields)
                            ))
        
        return PlagiarismReport(
            matches=matches,
            total_files=len(parsed_files),
            total_matches_found=len(matches)
        )
```

---

## 9. Multi-Agent Pipeline Execution

### `app.py` - Upload Route with Agent Pipeline

```python
@app.route('/upload', methods=['POST'])
def upload_files():
    """Handle file uploads and initiate plagiarism check."""
    files = request.files.getlist('files[]')
    valid_files = [f for f in files if f.filename and allowed_file(f.filename)]
    
    # Create unique session directory
    session_id = str(uuid.uuid4())
    session_dir = os.path.join(app.config['UPLOAD_FOLDER'], session_id)
    os.makedirs(session_dir, exist_ok=True)
    
    # Save and process files
    file_paths = []
    for file in valid_files:
        filename = secure_filename(file.filename)
        filepath = os.path.join(session_dir, filename)
        file.save(filepath)
        file_paths.append((filepath, filename))
    
    # Process files
    parsed_files = file_processor.process_multiple_files(file_paths)
    
    # Detect plagiarism (core algorithm)
    report = plagiarism_detector.detect_plagiarism(parsed_files)
    
    # ============================================
    # MULTI-AGENT PIPELINE
    # ============================================
    
    # Agent 1: Plagiarism Analysis Agent
    # Analyzes the detection results to identify patterns and insights
    analysis_response = app.analysis_agent.execute(report)
    
    # Agent 2: Report Generator Agent
    # Takes analysis and generates comprehensive report
    report_response = app.report_agent.execute(report, analysis_response.data)
    
    # ============================================
    
    # Cache results
    app.analysis_cache[session_id] = {
        'report': report,
        'analysis': analysis_response,
        'generated_report': report_response,
        'parsed_files': parsed_files,
        'agents_used': [
            app.analysis_agent.name,
            app.report_agent.name
        ]
    }
    
    return redirect(url_for('results', session_id=session_id))
```

---

## 10. Gender Detection for Scripts

### `agents/script_agent.py`

```python
# Indian name databases for gender detection
FEMALE_NAMES = {
    'priya', 'neha', 'pooja', 'anjali', 'divya', 'sneha', 'kavita', 'sunita', 
    'meena', 'rekha', 'suman', 'geeta', 'anita', 'shweta', 'swati', 'preeti',
    'sakshi', 'khushi', 'aishwarya', 'shruti', 'aditi', 'deepika', 'kritika',
    'riya', 'sia', 'aanya', 'saanvi', 'pari', 'myra', 'kiara', 'anvi', 'aadya'
}

MALE_NAMES = {
    'rahul', 'amit', 'vijay', 'raj', 'sunil', 'anil', 'rajesh', 'suresh',
    'mukesh', 'rakesh', 'dinesh', 'mahesh', 'ramesh', 'naresh', 'yogesh',
    'arjun', 'karan', 'varun', 'tarun', 'arun', 'nikhil', 'akhil', 'sahil',
    'rohit', 'mohit', 'sumit', 'amit', 'lalit', 'puneet', 'naveen', 'praveen'
}

def _detect_gender(self, name: str) -> str:
    """Detect gender from name for proper salutation."""
    if not name:
        return 'unknown'
    
    first_name = name.strip().split()[0].lower()
    
    if first_name in FEMALE_NAMES:
        return 'female'
    if first_name in MALE_NAMES:
        return 'male'
    
    # Check suffix for clues
    last_name = name.strip().split()[-1].lower() if len(name.split()) > 1 else ''
    if last_name == 'kaur' or last_name == 'kumari':
        return 'female'
    
    return 'unknown'

def _get_salutation(self, gender: str) -> str:
    """Get appropriate salutation based on gender."""
    salutations = {
        'female': 'Ma\'am',
        'male': 'Sir',
        'unknown': 'Sir/Ma\'am'
    }
    return salutations.get(gender, 'Sir/Ma\'am')
```

---

This document provides ready-to-use code snippets for your project report. Each snippet is self-contained and demonstrates key functionality of the TnC Helper application.
