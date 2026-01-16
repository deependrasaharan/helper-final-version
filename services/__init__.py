"""
Services Package
Contains all service modules for the HR Plagiarism Checker application.
"""

from services.file_processor import FileProcessor, HRRecord, ParsedFile
from services.plagiarism_detector import PlagiarismDetector, PlagiarismMatch, PlagiarismReport
from services.ai_agent import AIAgent, AgentAnalysis

__all__ = [
    'FileProcessor',
    'HRRecord', 
    'ParsedFile',
    'PlagiarismDetector',
    'PlagiarismMatch',
    'PlagiarismReport',
    'AIAgent',
    'AgentAnalysis'
]
