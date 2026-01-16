# TnC Helper - Multi-Agent AI Architecture

## Overview
TnC Helper implements a **Multi-Agent AI Architecture** with 5 specialized agents, each designed for specific tasks. All agents are powered by OpenAI's GPT-4o model and inherit from a common `BaseAgent` class.

---

## Agent Architecture Diagram

```
                    ┌─────────────────────────────────────┐
                    │           BaseAgent (ABC)            │
                    │  - OpenAI client initialization     │
                    │  - Common API call methods          │
                    │  - JSON response parsing            │
                    └──────────────────┬──────────────────┘
                                       │
           ┌───────────────┬───────────┼───────────┬───────────────┐
           │               │           │           │               │
           ▼               ▼           ▼           ▼               ▼
    ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐
    │  Agent 1   │  │  Agent 2   │  │  Agent 3   │  │  Agent 4   │  │  Agent 5   │
    │ Plagiarism │  │  Report    │  │  Storage   │  │  Script    │  │   Call     │
    │  Analysis  │  │ Generator  │  │   Agent    │  │ Generator  │  │  Analysis  │
    └────────────┘  └────────────┘  └────────────┘  └────────────┘  └────────────┘
```

---

## Base Agent Class

The `BaseAgent` is an abstract base class that provides common functionality for all agents.

### Code: `agents/base_agent.py`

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
```

### Key Features:
- **Abstract Methods:** Forces all agents to implement `name`, `description`, `system_prompt`
- **OpenAI Integration:** Handles client initialization and API calls
- **Standard Response:** `AgentResponse` dataclass for consistent output format
- **Configuration Check:** `is_configured()` method to verify API key

---

## Agent 1: Plagiarism Analysis Agent

### Purpose
Analyzes plagiarism detection results to identify patterns, assess severity, and extract meaningful insights.

### File: `agents/plagiarism_agent.py`

```python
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
        return """You are the Plagiarism Analysis Agent, an expert at analyzing plagiarism detection results from student HR contact submissions.

YOUR ROLE:
You analyze raw plagiarism detection data to identify patterns, assess severity, and extract meaningful insights.

YOUR ANALYSIS SHOULD FOCUS ON:
1. PATTERN IDENTIFICATION
   - Clusters of files with high overlap
   - Systematic copying patterns
   - Potential collaboration groups

2. SEVERITY ASSESSMENT
   - Critical: Phone + Email + Name all match
   - High: Phone + Email match OR multiple matches between same files
   - Medium: Single field matches across multiple records
   - Low: Isolated name-only matches

3. KEY INSIGHTS
   - Which file pairs are most concerning
   - Types of matches found (phone, email, name combinations)
   - Statistical summary of findings

Be analytical, objective, and data-driven."""
```

### Configuration:
| Parameter | Value |
|-----------|-------|
| Model | gpt-4o-mini |
| Temperature | 0.3 |
| Max Tokens | 2000 |

### Input/Output:
- **Input:** `PlagiarismReport` object with matches and file summaries
- **Output:** `AgentResponse` with patterns, severity, and insights

---

## Agent 2: Report Generator Agent

### Purpose
Generates clear plagiarism verdicts with accurate file-by-file similarity breakdowns.

### File: `agents/report_agent.py`

```python
class ReportGeneratorAgent(BaseAgent):
    """
    AI Agent #2: Report Generator
    
    Generates clear plagiarism verdicts with accurate file-by-file similarity breakdowns.
    """
    
    @property
    def name(self) -> str:
        return "Report Generator Agent"
    
    @property
    def description(self) -> str:
        return "Generates clear plagiarism verdicts and file similarity breakdowns."
    
    @property
    def system_prompt(self) -> str:
        return """You are a Plagiarism Report Generator. Provide clear, factual assessments.

OUTPUT REQUIREMENTS:
1. VERDICT: Clear statement whether plagiarism is detected
2. CONFIDENCE: HIGH/MEDIUM/LOW based on evidence
3. SUMMARY: 2-3 factual sentences about findings
4. FILE ANALYSIS: Each file's similarity with other files

Be factual. No recommendations. No action items."""
    
    def _build_file_breakdown(self, report: PlagiarismReport) -> Dict[str, Dict]:
        """
        Build accurate file-by-file breakdown using actual pair percentages.
        Each file shows its similarity relationships with ALL other files it matches.
        """
        file_breakdown = {}
        file_relations = defaultdict(list)
        
        for summary in report.file_summaries:
            if summary.total_matches > 0:
                # Add relationship for both files
                file_relations[summary.file1].append({
                    'other_file': summary.file2,
                    'percentage': summary.plagiarism_percentage,
                    'matches': summary.total_matches
                })
                file_relations[summary.file2].append({
                    'other_file': summary.file1,
                    'percentage': summary.plagiarism_percentage,
                    'matches': summary.total_matches
                })
        
        return file_breakdown
```

### Configuration:
| Parameter | Value |
|-----------|-------|
| Model | gpt-4o-mini |
| Temperature | 0.3 |
| Max Tokens | 2000 |

### Output Format:
```json
{
  "verdict": "PLAGIARISM DETECTED",
  "confidence": "HIGH",
  "plagiarism_detected": true,
  "overall_match_percentage": 45,
  "summary": "Significant overlap detected between submitted files.",
  "file_breakdown": {
    "student1.xlsx": {
      "status": "high",
      "max_similarity": 65,
      "relations": [{"other_file": "student2.xlsx", "percentage": 65}]
    }
  }
}
```

---

## Agent 3: Storage Agent

### Purpose
Finds unique HR entries and stores them in Supabase database with deduplication.

### File: `agents/storage_agent.py`

```python
class StorageAgent(BaseAgent):
    """
    Agent 3: Storage Agent
    
    Responsibilities:
    - Analyzes all parsed HR records from uploaded files
    - Uses AI to identify truly unique entries (deduplication)
    - Stores unique entries in Supabase database
    - Returns summary of stored entries
    """
    
    def __init__(
        self, 
        api_key: Optional[str] = None, 
        model: str = "gpt-4o",
        supabase_url: Optional[str] = None,
        supabase_key: Optional[str] = None
    ):
        super().__init__(api_key=api_key, model=model, temperature=0.1, max_tokens=4000)
        self._name = "Storage Agent"
        self._description = "Finds unique HR entries and stores them in Supabase"
        
        # Supabase configuration
        self.supabase_url = supabase_url or os.getenv('SUPABASE_URL')
        self.supabase_key = supabase_key or os.getenv('SUPABASE_KEY')
    
    def execute(self, parsed_files: List[Any], plagiarism_report: Optional[Dict] = None) -> AgentResponse:
        """Execute the storage agent workflow."""
        # Step 1: Extract all records from parsed files
        all_records = self._extract_all_records(parsed_files)
        
        # Step 2: Use AI to identify unique entries
        unique_records = self._identify_unique_records(all_records, plagiarism_report)
        
        # Step 3: Store unique records in Supabase
        storage_result = self._store_in_supabase(unique_records)
        
        return AgentResponse(
            success=True,
            data={
                'total_records': len(all_records),
                'unique_records': len(unique_records),
                'stored_records': storage_result['stored_count']
            },
            agent_name=self.name
        )
    
    def _store_in_supabase(self, records: List[Dict]) -> Dict:
        """Store records in Supabase via REST API."""
        headers = {
            'apikey': self.supabase_key,
            'Authorization': f'Bearer {self.supabase_key}',
            'Content-Type': 'application/json',
            'Prefer': 'return=representation'
        }
        url = f"{self.supabase_url}/rest/v1/hr_contacts"
        
        # Insert records
        with httpx.Client() as client:
            response = client.post(url, headers=headers, json=records)
        
        return {'stored_count': len(records)}
```

### Configuration:
| Parameter | Value |
|-----------|-------|
| Model | gpt-4o |
| Temperature | 0.1 (low for consistency) |
| Max Tokens | 4000 |

### Supabase Integration:
- Uses REST API for CRUD operations
- Handles duplicate detection before insert
- Returns count of newly added vs already existing

---

## Agent 4: Script Generator Agent

### Purpose
Generates personalized calling scripts for HR outreach with gender detection and company-specific talking points.

### File: `agents/script_agent.py`

```python
class ScriptGeneratorAgent(BaseAgent):
    """
    Agent 4: Script Generator Agent
    
    Responsibilities:
    - Fetches college information from database
    - Generates personalized calling scripts based on HR/company info
    - Incorporates college selling points and statistics
    - Properly formats names and detects gender for salutations
    """
    
    # Name databases for gender detection
    FEMALE_NAMES = {
        'priya', 'neha', 'pooja', 'anjali', 'divya', 'sneha', 'kavita', 
        'sunita', 'meena', 'rekha', 'suman', 'geeta', 'anita', ...
    }
    
    MALE_NAMES = {
        'rahul', 'amit', 'vijay', 'raj', 'sunil', 'anil', 'rajesh',
        'suresh', 'mukesh', 'rakesh', 'dinesh', ...
    }
    
    def _detect_gender(self, name: str) -> str:
        """Detect gender from name for proper salutation."""
        first_name = name.strip().split()[0].lower()
        
        if first_name in self.FEMALE_NAMES:
            return 'female'
        if first_name in self.MALE_NAMES:
            return 'male'
        return 'unknown'
    
    def _format_name(self, name: str) -> str:
        """Format name with proper title case."""
        return ' '.join(word.capitalize() for word in name.strip().split())
    
    @property
    def system_prompt(self) -> str:
        return """You are an expert placement coordinator assistant for engineering colleges.
Your task is to generate personalized, professional calling scripts for reaching out to HR contacts.
You create engaging pitches that highlight relevant college strengths based on the company's industry.
Your scripts are warm, professional, and persuasive without being pushy."""
```

### Configuration:
| Parameter | Value |
|-----------|-------|
| Model | gpt-4o |
| Temperature | 0.7 (high for creativity) |
| Max Tokens | 3000 |

### Output Format:
```json
{
  "greeting": "Good morning, Ma'am. Am I speaking with Ms. Priya Sharma?",
  "introduction": "This is [Name] calling from CCET Chandigarh...",
  "pitch": "We have excellent students with strong technical skills...",
  "closing": "Would you be available for a brief discussion this week?",
  "talking_points": ["95% placement rate", "Strong coding culture", "Industry partnerships"]
}
```

---

## Agent 5: Call Analysis Agent

### Purpose
Analyzes call recordings using AssemblyAI for transcription and GPT-4o for feedback.

### File: `agents/call_analysis_agent.py`

```python
class CallAnalysisAgent(BaseAgent):
    """
    Agent 5: Call Analysis Agent
    
    Responsibilities:
    - Transcribes call recordings using AssemblyAI
    - Diarizes conversation to identify caller vs HR
    - Analyzes the conversation for improvements
    - Provides actionable feedback
    """
    
    def __init__(
        self, 
        api_key: Optional[str] = None, 
        model: str = "gpt-4o",
        assemblyai_key: Optional[str] = None
    ):
        super().__init__(api_key=api_key, model=model, temperature=0.5, max_tokens=4000)
        self.assemblyai_key = assemblyai_key or os.getenv('ASSEMBLYAI_API_KEY')
        
        if ASSEMBLYAI_AVAILABLE and self.assemblyai_key:
            aai.settings.api_key = self.assemblyai_key
    
    def execute(self, audio_file_path: str, context: Optional[Dict] = None) -> AgentResponse:
        """Analyze a call recording."""
        # Step 1: Transcribe with speaker diarization
        transcript_data = self._transcribe_audio(audio_file_path)
        
        # Step 2: Analyze the conversation using GPT-4o
        analysis = self._analyze_conversation(
            transcript_data['transcript'],
            transcript_data['utterances'],
            context
        )
        
        return AgentResponse(
            success=True,
            data={
                'transcript': transcript_data['transcript'],
                'utterances': transcript_data['utterances'],
                'duration': transcript_data['duration'],
                'analysis': analysis
            }
        )
    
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
            'transcript': transcript.text,
            'utterances': utterances,
            'duration': transcript.audio_duration
        }
    
    @property
    def system_prompt(self) -> str:
        return """You are an expert call analysis coach specializing in placement coordination calls.
You analyze conversations between college placement coordinators and HR professionals.
Your goal is to provide constructive, actionable feedback to improve call effectiveness.
Focus on: tone, professionalism, persuasion techniques, objection handling, and rapport building."""
```

### Configuration:
| Parameter | Value |
|-----------|-------|
| Model | gpt-4o |
| Temperature | 0.5 |
| Max Tokens | 4000 |

### Output Format:
```json
{
  "overall_rating": 7.5,
  "outcome": "Positive",
  "strengths": [
    "Clear introduction",
    "Good rapport building"
  ],
  "improvements": [
    "Handle objections more smoothly",
    "Add more specific talking points"
  ],
  "skills": {
    "communication": 8,
    "persuasion": 7,
    "professionalism": 9
  },
  "summary": "Good call with room for improvement in objection handling."
}
```

---

## Agent Factory Function

The `get_all_agents()` function creates all agents with shared configuration:

```python
def get_all_agents(
    api_key: str = None, 
    model: str = "gpt-4o-mini",
    supabase_url: str = None,
    supabase_key: str = None,
    assemblyai_key: str = None
) -> dict:
    """Factory function to create all agents with shared configuration."""
    return {
        'plagiarism_analysis': PlagiarismAnalysisAgent(api_key=api_key, model=model),
        'report_generator': ReportGeneratorAgent(api_key=api_key, model=model),
        'storage': StorageAgent(
            api_key=api_key, 
            model=model,
            supabase_url=supabase_url,
            supabase_key=supabase_key
        ),
        'script_generator': ScriptGeneratorAgent(
            api_key=api_key,
            model=model,
            supabase_url=supabase_url,
            supabase_key=supabase_key
        ),
        'call_analysis': CallAnalysisAgent(
            api_key=api_key,
            model=model,
            assemblyai_key=assemblyai_key
        )
    }
```

---

## Agent Summary Table

| # | Agent Name | Purpose | Temperature | External API |
|---|------------|---------|-------------|--------------|
| 1 | Plagiarism Analysis | Pattern detection | 0.3 | OpenAI |
| 2 | Report Generator | Verdict generation | 0.3 | OpenAI |
| 3 | Storage | Database management | 0.1 | OpenAI + Supabase |
| 4 | Script Generator | Calling scripts | 0.7 | OpenAI + Supabase |
| 5 | Call Analysis | Call feedback | 0.5 | OpenAI + AssemblyAI |
