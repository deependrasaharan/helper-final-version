# TnC Helper - Project Structure

## Directory Tree

```
helper-final-version/
│
├── app.py                      # Main Flask application (484 lines)
├── config.py                   # Configuration settings
├── requirements.txt            # Python dependencies
├── Procfile                    # Railway deployment config
├── runtime.txt                 # Python version spec
├── .env                        # Environment variables (not in git)
├── .gitignore                  # Git ignore rules
├── README.md                   # Project readme
│
├── agents/                     # AI Agent modules
│   ├── __init__.py            # Agent exports & factory
│   ├── base_agent.py          # Abstract base class
│   ├── plagiarism_agent.py    # Agent 1: Pattern analysis
│   ├── report_agent.py        # Agent 2: Report generation
│   ├── storage_agent.py       # Agent 3: Database storage
│   ├── script_agent.py        # Agent 4: Script generation
│   └── call_analysis_agent.py # Agent 5: Call analysis
│
├── services/                   # Core business logic
│   ├── __init__.py            # Service exports
│   ├── file_processor.py      # Excel/CSV parsing
│   ├── plagiarism_detector.py # Matching algorithm
│   └── ai_agent.py            # Legacy AI service
│
├── templates/                  # Jinja2 HTML templates
│   ├── base.html              # Base layout with CSS
│   ├── index.html             # Home/upload page
│   ├── results.html           # Analysis results
│   ├── database.html          # HR database view
│   ├── call_company.html      # Script generator
│   ├── analyze_call.html      # Call analysis
│   └── error.html             # Error page
│
├── uploads/                    # Temporary file storage
│   └── .gitkeep               # Keep folder in git
│
├── docs/                       # Documentation
│   ├── 01_PROJECT_OVERVIEW.md
│   ├── 02_DEPENDENCIES.md
│   ├── 03_AI_AGENTS.md
│   ├── 04_FEATURES.md
│   ├── 05_API_REFERENCE.md
│   └── 06_PROJECT_STRUCTURE.md
│
└── database/                   # Database scripts (optional)
```

---

## File Descriptions

### Root Files

| File | Purpose | Lines |
|------|---------|-------|
| `app.py` | Main Flask application with routes and API endpoints | ~484 |
| `config.py` | Configuration classes for different environments | ~80 |
| `requirements.txt` | Python package dependencies | ~25 |
| `Procfile` | Gunicorn command for Railway deployment | 1 |
| `runtime.txt` | Python version specification | 1 |
| `.env` | Environment variables (secrets) | ~8 |
| `.gitignore` | Files to exclude from git | ~40 |

---

## Module Details

### `app.py` - Main Application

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

def create_app(config_class=None):
    """Application factory function."""
    app = Flask(__name__)
    
    # Load configuration
    app.config.from_object(config_class or get_config())
    
    # Initialize services
    file_processor = FileProcessor(...)
    plagiarism_detector = PlagiarismDetector(...)
    
    # Initialize AI Agents
    agents = get_all_agents(
        api_key=app.config['OPENAI_API_KEY'],
        model=app.config['OPENAI_MODEL'],
        supabase_url=app.config.get('SUPABASE_URL'),
        supabase_key=app.config.get('SUPABASE_KEY'),
        assemblyai_key=app.config.get('ASSEMBLYAI_API_KEY')
    )
    
    # Define routes...
    @app.route('/')
    def index(): ...
    
    @app.route('/upload', methods=['POST'])
    def upload_files(): ...
    
    # ... more routes
    
    return app

app = create_app()
```

### `config.py` - Configuration

```python
class Config:
    """Base configuration class."""
    SECRET_KEY = os.getenv('SECRET_KEY', 'default-key')
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4o')
    ASSEMBLYAI_API_KEY = os.getenv('ASSEMBLYAI_API_KEY')
    SUPABASE_URL = os.getenv('SUPABASE_URL')
    SUPABASE_KEY = os.getenv('SUPABASE_KEY')
    
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB
    ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}
    ALLOWED_AUDIO_EXTENSIONS = {'mp4', 'mp3', 'wav', 'm4a', 'webm', 'ogg', 'flac'}
    
    PLAGIARISM_WEIGHTS = {
        'phone': 0.35,
        'email': 0.35,
        'hr_name': 0.30,
    }
    PLAGIARISM_THRESHOLD = 0.5

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False
```

---

## Agents Package

### `agents/__init__.py`

```python
"""
Agents Package
Contains all AI agents for the HR Plagiarism Checker application.
"""

from agents.base_agent import BaseAgent, AgentResponse
from agents.plagiarism_agent import PlagiarismAnalysisAgent
from agents.report_agent import ReportGeneratorAgent
from agents.storage_agent import StorageAgent
from agents.script_agent import ScriptGeneratorAgent
from agents.call_analysis_agent import CallAnalysisAgent

__all__ = [
    'BaseAgent', 'AgentResponse',
    'PlagiarismAnalysisAgent', 'ReportGeneratorAgent',
    'StorageAgent', 'ScriptGeneratorAgent', 'CallAnalysisAgent'
]

def get_all_agents(api_key, model, supabase_url, supabase_key, assemblyai_key) -> dict:
    """Factory function to create all agents."""
    return {
        'plagiarism_analysis': PlagiarismAnalysisAgent(api_key=api_key, model=model),
        'report_generator': ReportGeneratorAgent(api_key=api_key, model=model),
        'storage': StorageAgent(api_key, model, supabase_url, supabase_key),
        'script_generator': ScriptGeneratorAgent(api_key, model, supabase_url, supabase_key),
        'call_analysis': CallAnalysisAgent(api_key, model, assemblyai_key)
    }
```

### Agent Files

| File | Agent | Lines | Purpose |
|------|-------|-------|---------|
| `base_agent.py` | BaseAgent | ~150 | Abstract base class |
| `plagiarism_agent.py` | Agent 1 | ~200 | Pattern analysis |
| `report_agent.py` | Agent 2 | ~300 | Report generation |
| `storage_agent.py` | Agent 3 | ~450 | Database storage |
| `script_agent.py` | Agent 4 | ~450 | Script generation |
| `call_analysis_agent.py` | Agent 5 | ~380 | Call analysis |

---

## Services Package

### `services/__init__.py`

```python
"""
Services Package
Contains all service modules.
"""

from services.file_processor import FileProcessor, HRRecord, ParsedFile
from services.plagiarism_detector import PlagiarismDetector, PlagiarismMatch, PlagiarismReport

__all__ = [
    'FileProcessor', 'HRRecord', 'ParsedFile',
    'PlagiarismDetector', 'PlagiarismMatch', 'PlagiarismReport'
]
```

### `services/file_processor.py`

```python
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
    """Data class representing a parsed file."""
    filename: str
    records: List[HRRecord]
    total_rows: int
    parsing_errors: List[str]

class FileProcessor:
    """Service for processing Excel/CSV files."""
    
    COLUMN_PATTERNS = {
        'company_name': ['company', 'organization', ...],
        'email': ['email', 'e-mail', 'mail', ...],
        'phone': ['phone', 'mobile', 'contact', ...],
        ...
    }
    
    def process_multiple_files(self, file_paths) -> List[ParsedFile]:
        """Process multiple uploaded files."""
        ...
```

### `services/plagiarism_detector.py`

```python
@dataclass
class PlagiarismMatch:
    """Represents a match between two records."""
    record1: HRRecord
    record2: HRRecord
    match_type: str
    match_score: float
    matched_fields: Dict[str, bool]

@dataclass
class PlagiarismReport:
    """Complete plagiarism report."""
    matches: List[PlagiarismMatch]
    file_summaries: List[FilePlagiarismSummary]
    total_files: int
    total_records_analyzed: int
    total_matches_found: int
    critical_matches: int
    severity: str

class PlagiarismDetector:
    """Service for detecting plagiarism in HR records."""
    
    def __init__(self, weights, threshold):
        self.weights = weights
        self.threshold = threshold
    
    def detect_plagiarism(self, parsed_files) -> PlagiarismReport:
        """Detect plagiarism across all files."""
        ...
```

---

## Templates

| Template | Purpose | Features |
|----------|---------|----------|
| `base.html` | Base layout | CSS variables, navigation, footer |
| `index.html` | Home page | Drag-drop upload, feature cards |
| `results.html` | Results display | Verdict, stats, file breakdown |
| `database.html` | Database view | Search, filter, pagination |
| `call_company.html` | Script generator | Company cards, script display |
| `analyze_call.html` | Call analysis | Upload, transcript, feedback |
| `error.html` | Error page | Error message display |

### Template Inheritance

```
base.html
    ├── index.html
    ├── results.html
    ├── database.html
    ├── call_company.html
    ├── analyze_call.html
    └── error.html
```

---

## Code Statistics

| Category | Files | Lines (approx) |
|----------|-------|----------------|
| Python (Core) | 2 | ~560 |
| Python (Agents) | 7 | ~1,950 |
| Python (Services) | 4 | ~900 |
| HTML Templates | 7 | ~2,500 |
| **Total** | **20** | **~5,900** |
