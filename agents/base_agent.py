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
        """
        Initialize the base agent.
        
        Args:
            api_key: OpenAI API key (defaults to environment variable)
            model: OpenAI model to use
            temperature: Response randomness (0-1)
            max_tokens: Maximum response length
        """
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
        """
        Make a call to OpenAI API.
        
        Args:
            user_prompt: The user's prompt
            system_prompt: Override system prompt (optional)
            
        Returns:
            AI response text or None if failed
        """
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
            print(f"[{self.name}] OpenAI API error: {str(e)}")
            return None
    
    def _parse_json_response(self, response: str) -> Optional[Dict[str, Any]]:
        """
        Extract and parse JSON from AI response.
        
        Args:
            response: Raw AI response text
            
        Returns:
            Parsed JSON dict or None if parsing failed
        """
        if not response:
            return None
        
        try:
            # Try to find JSON in the response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start != -1 and json_end > json_start:
                json_str = response[json_start:json_end]
                return json.loads(json_str)
        except json.JSONDecodeError:
            pass
        
        return None
    
    @abstractmethod
    def execute(self, *args, **kwargs) -> AgentResponse:
        """
        Execute the agent's main task.
        Must be implemented by subclasses.
        """
        pass
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name='{self.name}', configured={self.is_configured()})>"
