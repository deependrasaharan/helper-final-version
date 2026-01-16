"""
Agents Package
Contains all AI agents for the HR Plagiarism Checker application.

Agent Architecture:
- BaseAgent: Abstract base class with common functionality
- PlagiarismAnalysisAgent: Analyzes detection results, identifies patterns
- ReportGeneratorAgent: Generates comprehensive reports and recommendations
- StorageAgent: Finds unique entries and stores them in Supabase
- ScriptGeneratorAgent: Generates personalized calling scripts for HR outreach
- CallAnalysisAgent: Analyzes call recordings for feedback and improvement

Future agents can easily be added by extending BaseAgent.
"""

from agents.base_agent import BaseAgent, AgentResponse
from agents.plagiarism_agent import PlagiarismAnalysisAgent
from agents.report_agent import ReportGeneratorAgent
from agents.storage_agent import StorageAgent
from agents.script_agent import ScriptGeneratorAgent
from agents.call_analysis_agent import CallAnalysisAgent

__all__ = [
    'BaseAgent',
    'AgentResponse',
    'PlagiarismAnalysisAgent',
    'ReportGeneratorAgent',
    'StorageAgent',
    'ScriptGeneratorAgent',
    'CallAnalysisAgent'
]


def get_all_agents(
    api_key: str = None, 
    model: str = "gpt-4o-mini",
    supabase_url: str = None,
    supabase_key: str = None,
    assemblyai_key: str = None
) -> dict:
    """
    Factory function to create all agents with shared configuration.
    
    Args:
        api_key: OpenAI API key
        model: Model to use for all agents
        supabase_url: Supabase project URL
        supabase_key: Supabase API key
        assemblyai_key: AssemblyAI API key
        
    Returns:
        Dictionary of initialized agents
    """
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
