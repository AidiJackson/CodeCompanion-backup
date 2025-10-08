"""Gemini Agent with Google AI API integration"""

import asyncio
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import logging

from .base_agent import BaseAgent, AgentCapability, AgentContext
from schemas.artifacts import AgentInput, AgentOutput, ArtifactType

logger = logging.getLogger(__name__)

@dataclass
class GeminiCapability(AgentCapability):
    agent_type: str = "gemini"
    model_type: str = "gemini-pro"
    primary_tasks: Optional[List[str]] = None
    produces_artifacts: Optional[List[ArtifactType]] = None
    avg_processing_time_minutes: float = 2.0
    quality_score: float = 0.88
    reliability_score: float = 0.85
    
    def __post_init__(self):
        if self.primary_tasks is None:
            self.primary_tasks = [
                "ui_design",
                "user_experience",
                "interface_optimization",
                "visual_design"
            ]
        if self.produces_artifacts is None:
            self.produces_artifacts = [
                ArtifactType.CODE,
                ArtifactType.DOCUMENTATION
            ]

class GeminiAgent(BaseAgent):
    """Gemini specialized agent for UI/UX and design tasks"""
    
    def __init__(self):
        super().__init__(
            agent_id="gemini_design_specialist",
            capabilities=GeminiCapability()
        )
    
    async def process_request(self, agent_input: AgentInput, context: AgentContext) -> AgentOutput:
        """Process UI/UX requests using Gemini"""
        try:
            # Use real Gemini API for processing
            from services.real_models import call_gemini
            
            # Create a specialized prompt for UI/UX design tasks
            prompt = f"""You are a Gemini design specialist focused on UI/UX. Your task is to {agent_input.task_description}

Provide design solutions including:
- User interface layouts
- User experience considerations
- Visual design elements
- Accessibility features
- Interactive components
- Design best practices

Focus on modern, user-friendly, and accessible design patterns."""

            # Call real Gemini API
            api_response = await call_gemini(prompt)
            
            if api_response and not api_response.startswith("[ERROR"):
                response = f"[Gemini Design Specialist]\n\n{api_response}"
            else:
                # Fallback message if API fails
                response = f"[Gemini Design] API unavailable. Task: {agent_input.task_description}"
            
            return AgentOutput(
                success=True,
                content=response,
                agent_id=self.agent_id,
                correlation_id=agent_input.correlation_id,
                metadata={
                    "model": "gemini-1.5-flash", 
                    "specialization": "ui_ux_design",
                    "api_used": bool(api_response and not api_response.startswith("[ERROR"))
                }
            )
            
        except Exception as e:
            return AgentOutput(
                success=False,
                content="",
                error_message=f"Gemini agent error: {str(e)}",
                agent_id=self.agent_id,
                correlation_id=agent_input.correlation_id,
            )
