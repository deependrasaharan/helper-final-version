# HR Plagiarism Checker

A web application that detects plagiarism in HR contact submissions using a **multi-agent AI architecture**. Compares phone numbers, emails, and HR names across multiple Excel/CSV files.

## Features

- 📁 **Multi-file Upload**: Upload 2-10 Excel/CSV files for comparison
- 🔍 **Smart Detection**: Compares phone numbers, emails, and HR names (not location/company)
- 🤖 **Multi-Agent AI**: Two specialized AI agents work together
- 💬 **Interactive Chat**: Ask follow-up questions about the analysis
- 📊 **Detailed Reports**: View match percentages, severity levels, and detailed comparisons
- 📥 **Export Results**: Download analysis as JSON

## Multi-Agent Architecture

The application uses a modular multi-agent system designed for easy extension:

### Current Agents (2 of 5)

| Agent | Purpose | Key Outputs |
|-------|---------|-------------|
| **Plagiarism Analysis Agent** | Analyzes detection results to identify patterns | Patterns, insights, high-risk pairs, severity |
| **Report Generator Agent** | Creates comprehensive, actionable reports | Executive summary, findings, recommendations |

### Agent Pipeline

```
Upload Files → File Processor → Plagiarism Detector
                                       ↓
                            Agent 1: Analysis Agent
                                       ↓
                            Agent 2: Report Generator
                                       ↓
                               Final Report + Chat
```

### Adding New Agents

To add agents 3-5, create a new file in `agents/`:

```python
from agents.base_agent import BaseAgent, AgentResponse

class MyNewAgent(BaseAgent):
    @property
    def name(self) -> str:
        return "My New Agent"
    
    @property
    def description(self) -> str:
        return "What this agent does"
    
    @property
    def system_prompt(self) -> str:
        return "Instructions for the AI..."
    
    def execute(self, *args, **kwargs) -> AgentResponse:
        # Your agent logic here
        pass
```

Then register in `agents/__init__.py` and add to the pipeline in `app.py`.

## Project Structure

```
helper-final-version/
├── app.py                    # Main Flask application
├── config.py                 # Configuration settings
├── requirements.txt          # Python dependencies
├── .env                      # Environment variables (API keys)
├── agents/                   # AI Agent modules
│   ├── __init__.py          # Agent package & factory
│   ├── base_agent.py        # Abstract base class for agents
│   ├── plagiarism_agent.py  # Agent 1: Plagiarism Analysis
│   └── report_agent.py      # Agent 2: Report Generator
├── services/
│   ├── __init__.py          # Services package
│   ├── file_processor.py    # Excel/CSV file parsing
│   ├── plagiarism_detector.py  # Core plagiarism detection
│   └── ai_agent.py          # Legacy single agent (deprecated)
├── templates/
│   ├── base.html            # Base template
│   ├── index.html           # Upload page
│   └── results.html         # Results page
└── uploads/                 # Temporary file storage
```

## Installation

### 1. Create Virtual Environment

```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

Create a `.env` file with your OpenAI API key:

```
OPENAI_API_KEY=your-api-key-here
OPENAI_MODEL=gpt-4o-mini  # Optional, defaults to gpt-4o-mini
```

## Running the Application

```bash
# Development
python app.py

# Production (with gunicorn)
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

Visit `http://localhost:5000` in your browser.

## How Plagiarism Detection Works

### What IS Considered Plagiarism:
- ✅ Matching phone numbers between files
- ✅ Matching email addresses between files
- ✅ Matching HR names between files

### What is NOT Considered Plagiarism:
- ❌ Companies from the same city/location
- ❌ Same company name (students can research same companies)

### Scoring Weights:
- Phone Match: 35%
- Email Match: 35%
- HR Name Match: 30%

A match is flagged when the combined score exceeds 50%.

## Excel File Format

The application automatically detects columns based on common patterns. Expected columns:
- Company Name
- Location/City
- HR Name / Contact Person
- Designation / Title
- Email
- Phone / Mobile
- LinkedIn URL (optional)

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Home page with upload form |
| `/upload` | POST | Upload files and start analysis |
| `/results/<session_id>` | GET | View analysis results |
| `/api/chat` | POST | Ask follow-up questions |
| `/api/export/<session_id>` | GET | Export results as JSON |
| `/health` | GET | Health check endpoint |

## Configuration Options

Edit `config.py` to customize:

```python
# Plagiarism detection weights
PLAGIARISM_WEIGHTS = {
    'phone': 0.35,
    'email': 0.35,
    'hr_name': 0.30,
}

# Threshold for flagging (0-1 scale)
PLAGIARISM_THRESHOLD = 0.5

# File upload limits
MAX_FILES = 10
MIN_FILES = 2
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
```

## Deployment

### Docker (Recommended)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

### Environment Variables for Production

```
FLASK_ENV=production
SECRET_KEY=your-secure-secret-key
OPENAI_API_KEY=your-api-key
```

## Adding New Features

The codebase is modular and designed for extensibility:

1. **New file formats**: Edit `services/file_processor.py`
2. **Detection rules**: Edit `services/plagiarism_detector.py`
3. **AI prompts**: Edit `services/ai_agent.py`
4. **UI changes**: Edit templates in `templates/`

## License

MIT License - Feel free to use and modify as needed.
