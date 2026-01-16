"""
Call Analysis Agent Module
Agent 5: Analyzes call recordings using AssemblyAI for transcription and GPT-4o for feedback.
"""

import os
import json
from typing import Dict, Any, Optional, List
from datetime import datetime

from agents.base_agent import BaseAgent, AgentResponse

try:
    import assemblyai as aai
    ASSEMBLYAI_AVAILABLE = True
except ImportError:
    ASSEMBLYAI_AVAILABLE = False
    print("Warning: assemblyai not installed. Call analysis will not work.")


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
        """
        Initialize the Call Analysis Agent.
        
        Args:
            api_key: OpenAI API key
            model: OpenAI model to use
            assemblyai_key: AssemblyAI API key
        """
        super().__init__(api_key=api_key, model=model, temperature=0.5, max_tokens=4000)
        self._name = "Call Analysis Agent"
        self._description = "Analyzes call recordings for feedback and improvement suggestions"
        
        # AssemblyAI configuration
        self.assemblyai_key = assemblyai_key or os.getenv('ASSEMBLYAI_API_KEY')
        
        if ASSEMBLYAI_AVAILABLE and self.assemblyai_key:
            aai.settings.api_key = self.assemblyai_key
    
    @property
    def name(self) -> str:
        return self._name
    
    @property
    def description(self) -> str:
        return self._description
    
    @property
    def system_prompt(self) -> str:
        """Return the system prompt for this agent."""
        return """You are an expert call analysis coach specializing in placement coordination calls.
You analyze conversations between college placement coordinators and HR professionals.
Your goal is to provide constructive, actionable feedback to improve call effectiveness.
Focus on: tone, professionalism, persuasion techniques, objection handling, and rapport building.
Be encouraging while pointing out specific areas for improvement."""
    
    def is_configured(self) -> bool:
        """Check if both APIs are configured."""
        return bool(self.client and self.assemblyai_key and ASSEMBLYAI_AVAILABLE)
    
    def execute(
        self, 
        audio_file_path: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Analyze a call recording.
        
        Args:
            audio_file_path: Path to the audio/video file
            context: Optional context about the call (company name, HR name, etc.)
            
        Returns:
            AgentResponse with analysis results
        """
        try:
            if not ASSEMBLYAI_AVAILABLE:
                return AgentResponse(
                    success=False,
                    error="AssemblyAI library not installed. Run: pip install assemblyai",
                    agent_name=self.name
                )
            
            if not self.assemblyai_key:
                return AgentResponse(
                    success=False,
                    error="AssemblyAI API key not configured. Set ASSEMBLYAI_API_KEY in .env",
                    agent_name=self.name
                )
            
            # Step 1: Transcribe with speaker diarization
            transcript_data = self._transcribe_audio(audio_file_path)
            
            if not transcript_data['success']:
                return AgentResponse(
                    success=False,
                    error=transcript_data['error'],
                    agent_name=self.name
                )
            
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
                    'speaker_count': transcript_data['speaker_count'],
                    'analysis': analysis
                },
                agent_name=self.name
            )
            
        except Exception as e:
            return AgentResponse(
                success=False,
                error=f"Call analysis error: {str(e)}",
                agent_name=self.name
            )
    
    def _transcribe_audio(self, audio_file_path: str) -> Dict[str, Any]:
        """
        Transcribe audio file with speaker diarization.
        
        Args:
            audio_file_path: Path to the audio file
            
        Returns:
            Dictionary with transcript data
        """
        try:
            # Configure transcription with speaker diarization
            config = aai.TranscriptionConfig(
                speaker_labels=True,
                speakers_expected=2,  # Caller and HR
                language_detection=True
            )
            
            transcriber = aai.Transcriber()
            transcript = transcriber.transcribe(audio_file_path, config=config)
            
            if transcript.status == aai.TranscriptStatus.error:
                return {
                    'success': False,
                    'error': f"Transcription failed: {transcript.error}"
                }
            
            # Process utterances (speaker-labeled segments)
            utterances = []
            speakers = set()
            
            if transcript.utterances:
                for utterance in transcript.utterances:
                    speakers.add(utterance.speaker)
                    utterances.append({
                        'speaker': utterance.speaker,
                        'text': utterance.text,
                        'start': utterance.start / 1000,  # Convert to seconds
                        'end': utterance.end / 1000,
                        'confidence': utterance.confidence
                    })
            
            # Calculate duration
            duration_seconds = 0
            if transcript.audio_duration:
                duration_seconds = transcript.audio_duration
            elif utterances:
                duration_seconds = utterances[-1]['end']
            
            return {
                'success': True,
                'transcript': transcript.text,
                'utterances': utterances,
                'duration': duration_seconds,
                'speaker_count': len(speakers)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"Transcription error: {str(e)}"
            }
    
    def _analyze_conversation(
        self, 
        full_transcript: str,
        utterances: List[Dict[str, Any]],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Analyze the conversation using GPT-4o.
        
        Args:
            full_transcript: Complete transcript text
            utterances: Speaker-labeled utterances
            context: Optional context about the call
            
        Returns:
            Analysis results
        """
        # Format the conversation with speaker labels
        formatted_conversation = self._format_conversation(utterances)
        
        context_info = ""
        if context:
            context_info = f"""
CALL CONTEXT:
- Company: {context.get('company_name', 'Unknown')}
- HR Contact: {context.get('hr_name', 'Unknown')}
- Purpose: Placement drive invitation call
"""
        
        prompt = f"""Analyze this placement coordination call between a college representative (likely Speaker A) and an HR professional (likely Speaker B).

{context_info}

CONVERSATION TRANSCRIPT:
{formatted_conversation}

Provide a comprehensive analysis in JSON format:
{{
    "overall_rating": <1-10 score>,
    "call_outcome": "successful/partially_successful/unsuccessful/unclear",
    "duration_assessment": "appropriate/too_short/too_long",
    
    "speaker_identification": {{
        "speaker_a_likely": "Caller (College Representative) or HR",
        "speaker_b_likely": "HR or Caller (College Representative)",
        "confidence": "high/medium/low"
    }},
    
    "what_went_well": [
        "Specific positive point 1",
        "Specific positive point 2",
        "Specific positive point 3"
    ],
    
    "areas_for_improvement": [
        {{
            "issue": "Specific issue",
            "suggestion": "How to improve",
            "example": "Example of better phrasing if applicable"
        }}
    ],
    
    "key_moments": [
        {{
            "moment": "Description of key moment",
            "assessment": "positive/negative/neutral",
            "note": "Why this matters"
        }}
    ],
    
    "objection_handling": {{
        "objections_raised": ["List of objections if any"],
        "handling_quality": "excellent/good/fair/poor/no_objections",
        "suggestions": "How objections could be handled better"
    }},
    
    "rapport_building": {{
        "score": <1-10>,
        "observations": "Notes on rapport building"
    }},
    
    "professionalism": {{
        "score": <1-10>,
        "observations": "Notes on professionalism"
    }},
    
    "persuasion_effectiveness": {{
        "score": <1-10>,
        "observations": "Notes on persuasion techniques"
    }},
    
    "actionable_tips": [
        "Specific tip 1 for next call",
        "Specific tip 2 for next call",
        "Specific tip 3 for next call"
    ],
    
    "summary": "2-3 sentence overall summary of the call"
}}"""

        try:
            if self.client:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    response_format={"type": "json_object"}
                )
                
                return json.loads(response.choices[0].message.content)
            else:
                return self._get_fallback_analysis()
                
        except Exception as e:
            print(f"Analysis error: {e}")
            return self._get_fallback_analysis()
    
    def _format_conversation(self, utterances: List[Dict[str, Any]]) -> str:
        """Format utterances into readable conversation."""
        if not utterances:
            return "No speaker-labeled transcript available."
        
        lines = []
        for u in utterances:
            timestamp = f"[{self._format_time(u['start'])}]"
            speaker = f"Speaker {u['speaker']}"
            lines.append(f"{timestamp} {speaker}: {u['text']}")
        
        return "\n".join(lines)
    
    def _format_time(self, seconds: float) -> str:
        """Format seconds into MM:SS format."""
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes:02d}:{secs:02d}"
    
    def _get_fallback_analysis(self) -> Dict[str, Any]:
        """Return fallback analysis when AI is not available."""
        return {
            "overall_rating": 5,
            "call_outcome": "unclear",
            "duration_assessment": "appropriate",
            "speaker_identification": {
                "speaker_a_likely": "Caller (College Representative)",
                "speaker_b_likely": "HR Professional",
                "confidence": "low"
            },
            "what_went_well": [
                "Call was completed",
                "Basic introduction was made"
            ],
            "areas_for_improvement": [
                {
                    "issue": "Analysis unavailable",
                    "suggestion": "Configure OpenAI API for detailed analysis",
                    "example": "N/A"
                }
            ],
            "key_moments": [],
            "objection_handling": {
                "objections_raised": [],
                "handling_quality": "no_objections",
                "suggestions": "N/A"
            },
            "rapport_building": {"score": 5, "observations": "Unable to analyze"},
            "professionalism": {"score": 5, "observations": "Unable to analyze"},
            "persuasion_effectiveness": {"score": 5, "observations": "Unable to analyze"},
            "actionable_tips": [
                "Ensure clear audio quality for better analysis",
                "Practice the standard script before calls"
            ],
            "summary": "Call analysis requires OpenAI API configuration for detailed feedback."
        }
