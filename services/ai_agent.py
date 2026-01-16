"""
AI Agent Service
Uses OpenAI to analyze plagiarism results and generate intelligent reports.
"""

import os
import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from openai import OpenAI

from services.plagiarism_detector import PlagiarismReport, PlagiarismMatch


@dataclass
class AgentAnalysis:
    """Represents the AI agent's analysis of plagiarism results."""
    summary: str = ""
    key_findings: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    severity_assessment: str = ""
    detailed_analysis: str = ""
    student_pairs_of_concern: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            'summary': self.summary,
            'key_findings': self.key_findings,
            'recommendations': self.recommendations,
            'severity_assessment': self.severity_assessment,
            'detailed_analysis': self.detailed_analysis,
            'student_pairs_of_concern': self.student_pairs_of_concern
        }


class AIAgent:
    """
    AI Agent that uses OpenAI to analyze plagiarism results
    and generate intelligent, actionable reports.
    """
    
    SYSTEM_PROMPT = """You are an expert academic integrity analyst specializing in detecting plagiarism in HR contact submissions. Your task is to analyze plagiarism detection results from student submissions where students submit Excel/CSV files containing HR contact information they've gathered.

CONTEXT:
- Students are tasked with finding HR contacts from various companies
- Each student should independently research and find unique HR contacts
- Plagiarism is indicated when multiple students submit the same HR contact details
- Key indicators of plagiarism: matching phone numbers, email addresses, and HR names
- Location and company name alone do NOT indicate plagiarism (multiple students can contact companies in the same city)

YOUR ANALYSIS SHOULD:
1. Provide a clear, concise summary of the plagiarism findings
2. Identify the most concerning matches (those with highest confidence)
3. Group related matches to identify potential collaboration patterns
4. Assess the severity of plagiarism based on:
   - Number of matches
   - Type of matches (phone+email+name is more serious than just name)
   - Percentage of records affected
5. Provide actionable recommendations for instructors

IMPORTANT CONSIDERATIONS:
- A single phone number or email match is strong evidence of copying
- Multiple matches between the same pair of files indicates systematic copying
- Name matches alone should be treated with caution (common names exist)
- Focus on patterns, not just individual matches

Be professional, objective, and provide evidence-based conclusions."""

    def __init__(self, api_key: str = None, model: str = "gpt-4o-mini"):
        """
        Initialize the AI agent.
        
        Args:
            api_key: OpenAI API key (defaults to environment variable)
            model: OpenAI model to use
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.model = model
        self.client = None
        
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key)
    
    def is_configured(self) -> bool:
        """Check if the AI agent is properly configured."""
        return self.client is not None and self.api_key is not None
    
    def _prepare_report_for_analysis(self, report: PlagiarismReport) -> str:
        """
        Prepare the plagiarism report data for AI analysis.
        """
        data = {
            "overview": {
                "total_files_analyzed": report.total_files,
                "total_records_analyzed": report.total_records_analyzed,
                "total_matches_found": report.total_matches_found,
                "critical_matches": report.critical_matches,
                "initial_severity": report.severity
            },
            "file_pair_summaries": [s.to_dict() for s in report.file_summaries[:20]],  # Top 20
            "top_matches": []
        }
        
        # Include top 30 matches with details
        for match in report.matches[:30]:
            match_data = {
                "file1": match.record1.source_file,
                "file2": match.record2.source_file,
                "row1": match.record1.row_number,
                "row2": match.record2.row_number,
                "match_score": match.match_score,
                "match_type": match.match_type,
                "matched_fields": match.matched_fields,
                "record1": {
                    "company": match.record1.company_name,
                    "hr_name": match.record1.hr_name,
                    "email": match.record1.email,
                    "phone": match.record1.phone
                },
                "record2": {
                    "company": match.record2.company_name,
                    "hr_name": match.record2.hr_name,
                    "email": match.record2.email,
                    "phone": match.record2.phone
                }
            }
            data["top_matches"].append(match_data)
        
        return json.dumps(data, indent=2)
    
    def _create_analysis_prompt(self, report_data: str) -> str:
        """Create the analysis prompt for the AI."""
        return f"""Analyze the following plagiarism detection results from student HR contact submissions:

```json
{report_data}
```

Please provide your analysis in the following JSON format:
{{
    "summary": "A 2-3 sentence overview of the findings",
    "key_findings": ["Finding 1", "Finding 2", ...],
    "severity_assessment": "Your assessment of overall severity and why",
    "student_pairs_of_concern": [
        {{
            "file1": "filename1",
            "file2": "filename2",
            "concern_level": "high/medium/low",
            "reason": "Why this pair is concerning"
        }}
    ],
    "recommendations": ["Recommendation 1", "Recommendation 2", ...],
    "detailed_analysis": "A detailed paragraph explaining patterns, concerns, and evidence"
}}

Provide thorough, evidence-based analysis."""
    
    def analyze_plagiarism(self, report: PlagiarismReport) -> AgentAnalysis:
        """
        Analyze the plagiarism report using AI.
        
        Args:
            report: The PlagiarismReport to analyze
            
        Returns:
            AgentAnalysis with AI-generated insights
        """
        analysis = AgentAnalysis()
        
        # If no matches found, return simple analysis
        if report.total_matches_found == 0:
            analysis.summary = "No plagiarism detected across the submitted files."
            analysis.key_findings = ["No matching HR contacts found between any files."]
            analysis.severity_assessment = "None - All submissions appear to be unique."
            analysis.recommendations = [
                "No action required - all submissions appear to be original work."
            ]
            analysis.detailed_analysis = (
                "The plagiarism detection system analyzed all submitted files and found "
                "no matching phone numbers, email addresses, or HR names across different "
                "student submissions. This indicates that students have independently "
                "researched and compiled their HR contact lists."
            )
            return analysis
        
        # Check if AI is configured
        if not self.is_configured():
            # Return basic analysis without AI
            analysis.summary = f"Found {report.total_matches_found} potential plagiarism matches across {report.total_files} files."
            analysis.key_findings = [
                f"Total matches found: {report.total_matches_found}",
                f"Critical matches (high confidence): {report.critical_matches}",
                f"Severity level: {report.severity}"
            ]
            analysis.severity_assessment = f"Initial severity: {report.severity}"
            analysis.recommendations = [
                "Review the detailed matches below for more information.",
                "Configure OpenAI API key for AI-powered analysis."
            ]
            return analysis
        
        try:
            # Prepare data and get AI analysis
            report_data = self._prepare_report_for_analysis(report)
            prompt = self._create_analysis_prompt(report_data)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=2000
            )
            
            # Parse the AI response
            ai_response = response.choices[0].message.content
            
            # Try to extract JSON from the response
            try:
                # Find JSON in the response
                json_start = ai_response.find('{')
                json_end = ai_response.rfind('}') + 1
                if json_start != -1 and json_end > json_start:
                    json_str = ai_response[json_start:json_end]
                    ai_data = json.loads(json_str)
                    
                    analysis.summary = ai_data.get('summary', '')
                    analysis.key_findings = ai_data.get('key_findings', [])
                    analysis.severity_assessment = ai_data.get('severity_assessment', '')
                    analysis.student_pairs_of_concern = ai_data.get('student_pairs_of_concern', [])
                    analysis.recommendations = ai_data.get('recommendations', [])
                    analysis.detailed_analysis = ai_data.get('detailed_analysis', '')
                else:
                    # Couldn't find JSON, use raw response
                    analysis.summary = "AI analysis completed."
                    analysis.detailed_analysis = ai_response
            except json.JSONDecodeError:
                # Couldn't parse JSON, use raw response
                analysis.summary = "AI analysis completed."
                analysis.detailed_analysis = ai_response
                
        except Exception as e:
            # AI analysis failed, return basic analysis
            analysis.summary = f"AI analysis failed: {str(e)}"
            analysis.key_findings = [
                f"Total matches found: {report.total_matches_found}",
                f"Critical matches: {report.critical_matches}",
                f"Severity: {report.severity}"
            ]
            analysis.recommendations = [
                "Review the matches manually.",
                f"Error details: {str(e)}"
            ]
        
        return analysis
    
    def generate_follow_up_response(self, question: str, report: PlagiarismReport, 
                                     previous_analysis: AgentAnalysis) -> str:
        """
        Generate a response to a follow-up question about the analysis.
        
        Args:
            question: The user's follow-up question
            report: The original plagiarism report
            previous_analysis: The previous AI analysis
            
        Returns:
            AI-generated response to the question
        """
        if not self.is_configured():
            return "AI is not configured. Please set the OPENAI_API_KEY environment variable."
        
        try:
            context = f"""Previous Analysis Summary: {previous_analysis.summary}

Key Findings: {json.dumps(previous_analysis.key_findings)}

Total Matches: {report.total_matches_found}
Critical Matches: {report.critical_matches}
Severity: {report.severity}

File Summaries: {json.dumps([s.to_dict() for s in report.file_summaries[:10]])}"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"}
                ],
                temperature=0.5,
                max_tokens=1000
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"Error generating response: {str(e)}"
