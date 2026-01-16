"""
Plagiarism Analysis Agent
AI agent specialized in analyzing plagiarism detection results.
"""

import json
from typing import Dict, List, Any

from agents.base_agent import BaseAgent, AgentResponse
from services.plagiarism_detector import PlagiarismReport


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

CONTEXT:
- Students submit Excel/CSV files with HR contacts they've researched
- Plagiarism is detected when multiple students submit the same HR contact
- Key indicators: matching phone numbers, emails, and HR names
- Location and company name alone do NOT indicate plagiarism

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

4. EVIDENCE STRENGTH
   - Phone/Email matches are strong evidence
   - Name-only matches should be treated cautiously

Be analytical, objective, and data-driven. Focus on patterns, not individual judgments."""

    def _prepare_data_for_analysis(self, report: PlagiarismReport) -> str:
        """Prepare the plagiarism report data for analysis."""
        data = {
            "statistics": {
                "total_files": report.total_files,
                "total_records": report.total_records_analyzed,
                "total_matches": report.total_matches_found,
                "critical_matches": report.critical_matches,
                "initial_severity": report.severity
            },
            "file_pair_summaries": [s.to_dict() for s in report.file_summaries[:15]],
            "match_details": []
        }
        
        # Include top 25 matches
        for match in report.matches[:25]:
            data["match_details"].append({
                "files": [match.record1.source_file, match.record2.source_file],
                "rows": [match.record1.row_number, match.record2.row_number],
                "score": match.match_score,
                "type": match.match_type,
                "matched": match.matched_fields,
                "contacts": {
                    "record1": {
                        "name": match.record1.hr_name,
                        "email": match.record1.email,
                        "phone": match.record1.phone,
                        "company": match.record1.company_name
                    },
                    "record2": {
                        "name": match.record2.hr_name,
                        "email": match.record2.email,
                        "phone": match.record2.phone,
                        "company": match.record2.company_name
                    }
                }
            })
        
        return json.dumps(data, indent=2)
    
    def execute(self, report: PlagiarismReport) -> AgentResponse:
        """
        Analyze the plagiarism report.
        
        Args:
            report: PlagiarismReport from the detection service
            
        Returns:
            AgentResponse with analysis results
        """
        response = AgentResponse(agent_name=self.name)
        
        # Handle case with no matches
        if report.total_matches_found == 0:
            response.data = {
                "severity": "none",
                "summary": "No plagiarism detected across submitted files.",
                "patterns": [],
                "high_risk_pairs": [],
                "insights": ["All submissions appear to contain unique HR contacts."],
                "evidence_strength": "N/A"
            }
            return response
        
        # Check if AI is configured
        if not self.is_configured():
            response.data = {
                "severity": report.severity,
                "summary": f"Found {report.total_matches_found} potential matches across {report.total_files} files.",
                "patterns": [f"Critical matches: {report.critical_matches}"],
                "high_risk_pairs": [s.to_dict() for s in report.file_summaries[:5]],
                "insights": ["AI analysis unavailable - configure OpenAI API key for detailed insights."],
                "evidence_strength": "Data-only analysis"
            }
            return response
        
        # Prepare and send to AI
        report_data = self._prepare_data_for_analysis(report)
        
        prompt = f"""Analyze this plagiarism detection data and provide your analysis in JSON format:

{report_data}

Respond with this exact JSON structure:
{{
    "severity": "none|low|medium|high|critical",
    "summary": "2-3 sentence summary of findings",
    "patterns": ["Pattern 1 identified", "Pattern 2 identified", ...],
    "high_risk_pairs": [
        {{"file1": "filename", "file2": "filename", "risk_level": "high/critical", "reason": "why"}}
    ],
    "insights": ["Key insight 1", "Key insight 2", ...],
    "evidence_strength": "Assessment of how strong the evidence is",
    "match_breakdown": {{
        "phone_email_matches": 0,
        "phone_only": 0,
        "email_only": 0,
        "name_only": 0
    }}
}}"""

        try:
            ai_response = self._call_openai(prompt)
            parsed = self._parse_json_response(ai_response)
            
            if parsed:
                response.data = parsed
            else:
                response.data = {
                    "severity": report.severity,
                    "summary": ai_response or "Analysis completed.",
                    "patterns": [],
                    "high_risk_pairs": [],
                    "insights": [],
                    "evidence_strength": "Unknown"
                }
                
        except Exception as e:
            response.success = False
            response.error = str(e)
            response.data = {
                "severity": report.severity,
                "summary": f"Analysis error: {str(e)}",
                "patterns": [],
                "high_risk_pairs": [],
                "insights": []
            }
        
        return response
