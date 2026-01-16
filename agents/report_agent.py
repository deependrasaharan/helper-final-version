"""
Report Generator Agent
AI agent specialized in generating clear plagiarism verdicts and file similarity analysis.
"""

import json
from typing import Dict, List, Any, Optional
from collections import defaultdict

from agents.base_agent import BaseAgent, AgentResponse
from services.plagiarism_detector import PlagiarismReport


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
        
        # Build a map of each file's relationships
        file_relations = defaultdict(list)
        
        for summary in report.file_summaries:
            if summary.total_matches > 0:
                # Add relationship for file1
                file_relations[summary.file1].append({
                    'other_file': summary.file2,
                    'percentage': summary.plagiarism_percentage,
                    'matches': summary.total_matches
                })
                # Add relationship for file2
                file_relations[summary.file2].append({
                    'other_file': summary.file1,
                    'percentage': summary.plagiarism_percentage,
                    'matches': summary.total_matches
                })
        
        # Get all unique files
        all_files = set()
        for summary in report.file_summaries:
            all_files.add(summary.file1)
            all_files.add(summary.file2)
        
        # Build breakdown for each file
        for filename in all_files:
            relations = file_relations.get(filename, [])
            
            if not relations:
                # No matches - file is unique
                file_breakdown[filename] = {
                    'status': 'unique',
                    'max_similarity': 0,
                    'relations': [],
                    'details': 'No matches found with other files'
                }
            else:
                # Sort by percentage descending
                relations = sorted(relations, key=lambda x: -x['percentage'])
                max_pct = relations[0]['percentage']
                
                # Determine status based on max similarity
                if max_pct >= 50:
                    status = 'high'
                elif max_pct >= 20:
                    status = 'medium'
                else:
                    status = 'low'
                
                # Build details string
                if len(relations) == 1:
                    details = f"{relations[0]['percentage']:.1f}% similar to {relations[0]['other_file']}"
                else:
                    details_parts = [f"{r['percentage']:.1f}% with {r['other_file']}" for r in relations[:3]]
                    details = " · ".join(details_parts)
                
                file_breakdown[filename] = {
                    'status': status,
                    'max_similarity': max_pct,
                    'relations': relations,
                    'details': details
                }
        
        return file_breakdown

    def execute(
        self, 
        report: PlagiarismReport, 
        analysis_data: Dict[str, Any]
    ) -> AgentResponse:
        """Generate a concise plagiarism report."""
        response = AgentResponse(agent_name=self.name)
        
        # Build accurate file breakdown
        file_breakdown = self._build_file_breakdown(report)
        
        # Handle case with no matches
        if report.total_matches_found == 0:
            response.data = {
                'verdict': 'NO PLAGIARISM DETECTED',
                'confidence': 'HIGH',
                'plagiarism_detected': False,
                'overall_match_percentage': 0,
                'summary': 'All submitted files contain unique HR contacts. No matching records found.',
                'file_breakdown': file_breakdown
            }
            return response
        
        # Calculate overall match percentage
        total_records = report.total_records_analyzed
        matched_records = set()
        for match in report.matches:
            matched_records.add((match.record1.source_file, match.record1.row_number))
            matched_records.add((match.record2.source_file, match.record2.row_number))
        
        overall_match_pct = (len(matched_records) / total_records * 100) if total_records > 0 else 0
        
        # Check if AI is configured
        if not self.is_configured():
            response.data = self._generate_basic_report(report, analysis_data, file_breakdown, overall_match_pct)
            return response
        
        # Prepare context for AI
        context = self._prepare_context(report, analysis_data, file_breakdown, overall_match_pct)
        
        prompt = f"""Based on this plagiarism detection data, provide a clear verdict:

{context}

Respond in JSON format:
{{
    "verdict": "PLAGIARISM DETECTED" or "NO PLAGIARISM DETECTED" or "POSSIBLE PLAGIARISM",
    "confidence": "HIGH" or "MEDIUM" or "LOW",
    "plagiarism_detected": true/false,
    "overall_match_percentage": {overall_match_pct:.1f},
    "summary": "2-3 sentence factual summary - NO recommendations"
}}

Be factual. No action items."""

        try:
            ai_response = self._call_openai(prompt)
            if ai_response:
                parsed = self._parse_json_response(ai_response)
                if parsed:
                    response.data = parsed
                    response.data['file_breakdown'] = file_breakdown
                else:
                    response.data = self._generate_basic_report(report, analysis_data, file_breakdown, overall_match_pct)
            else:
                response.data = self._generate_basic_report(report, analysis_data, file_breakdown, overall_match_pct)
                
        except Exception as e:
            response.success = False
            response.error = str(e)
            response.data = self._generate_basic_report(report, analysis_data, file_breakdown, overall_match_pct)
        
        return response
    
    def _prepare_context(self, report: PlagiarismReport, analysis_data: Dict[str, Any], 
                         file_breakdown: Dict, overall_match_pct: float) -> str:
        """Prepare context for the AI prompt."""
        context = {
            "statistics": {
                "total_files": report.total_files,
                "total_records": report.total_records_analyzed,
                "total_matches": report.total_matches_found,
                "critical_matches": report.critical_matches,
                "overall_match_percentage": round(overall_match_pct, 1)
            },
            "severity": analysis_data.get("severity", report.severity),
            "file_pairs": [
                {
                    "files": f"{s.file1} ↔ {s.file2}",
                    "similarity": f"{s.plagiarism_percentage:.1f}%",
                    "matches": s.total_matches
                }
                for s in report.file_summaries[:10] if s.total_matches > 0
            ]
        }
        return json.dumps(context, indent=2)
    
    def _generate_basic_report(
        self, 
        report: PlagiarismReport, 
        analysis_data: Dict[str, Any],
        file_breakdown: Dict,
        overall_match_pct: float
    ) -> Dict[str, Any]:
        """Generate a basic report without AI."""
        severity = analysis_data.get("severity", report.severity)
        
        # Determine verdict
        if report.critical_matches > 5 or severity in ['critical', 'high']:
            verdict = "PLAGIARISM DETECTED"
            confidence = "HIGH"
            plagiarism_detected = True
        elif report.total_matches_found > 3:
            verdict = "POSSIBLE PLAGIARISM"
            confidence = "MEDIUM"
            plagiarism_detected = True
        else:
            verdict = "LOW SIMILARITY"
            confidence = "LOW"
            plagiarism_detected = False
        
        # Build summary
        summary = f"Analysis of {report.total_files} files found {report.total_matches_found} matching records. "
        if report.critical_matches > 0:
            summary += f"{report.critical_matches} are high-confidence matches. "
        if report.file_summaries:
            top = report.file_summaries[0]
            if top.total_matches > 0:
                summary += f"Highest similarity: {top.file1} and {top.file2} at {top.plagiarism_percentage:.1f}%."
        
        return {
            'verdict': verdict,
            'confidence': confidence,
            'plagiarism_detected': plagiarism_detected,
            'overall_match_percentage': round(overall_match_pct, 1),
            'summary': summary,
            'file_breakdown': file_breakdown
        }
    
    def generate_chat_response(
        self, 
        question: str, 
        report: PlagiarismReport,
        analysis_data: Dict[str, Any],
        report_data: Dict[str, Any],
        file_stats: List[Dict] = None
    ) -> str:
        """Generate a response to a follow-up question."""
        if not self.is_configured():
            return "AI chat is not available. Please configure the OpenAI API key."
        
        # Build complete file list
        file_breakdown = report_data.get('file_breakdown', {})
        all_files = list(file_breakdown.keys()) if file_breakdown else []
        if file_stats:
            all_files = list(set(all_files + [f['filename'] for f in file_stats]))
        
        # Identify unique/non-plagiarized files
        unique_files = [f for f, info in file_breakdown.items() if info.get('status') == 'unique']
        plagiarized_files = [f for f, info in file_breakdown.items() if info.get('status') != 'unique']
        
        context = f"""PLAGIARISM ANALYSIS RESULTS:

TOTAL FILES ANALYZED: {report.total_files}
ALL FILES: {', '.join(all_files)}

VERDICT: {report_data.get('verdict', 'N/A')}
OVERALL MATCH RATE: {report_data.get('overall_match_percentage', 0)}%
TOTAL MATCHES FOUND: {report.total_matches_found}
HIGH CONFIDENCE MATCHES: {report.critical_matches}

FILES WITH NO PLAGIARISM (UNIQUE): {', '.join(unique_files) if unique_files else 'None - all files have some matches'}
FILES WITH PLAGIARISM: {', '.join(plagiarized_files) if plagiarized_files else 'None'}

DETAILED FILE BREAKDOWN:
{json.dumps(file_breakdown, indent=2)}

User Question: {question}

Answer the question accurately using ONLY the data above. Be specific about file names."""

        try:
            response = self._call_openai(
                context, 
                system_prompt="Answer questions about plagiarism results. Be factual and concise."
            )
            return response or "Unable to generate response."
        except Exception as e:
            return f"Error: {str(e)}"
