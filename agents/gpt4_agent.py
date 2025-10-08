"""GPT-4 Agent with OpenAI API integration"""

import asyncio
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import logging

from .base_agent import BaseAgent, AgentCapability, AgentContext
from schemas.artifacts import AgentInput, AgentOutput, ArtifactType

logger = logging.getLogger(__name__)

@dataclass
class GPT4Capability(AgentCapability):
    agent_type: str = "gpt4"
    model_type: str = "gpt-4"
    primary_tasks: Optional[List[str]] = None
    produces_artifacts: Optional[List[ArtifactType]] = None
    avg_processing_time_minutes: float = 3.0
    quality_score: float = 0.95
    reliability_score: float = 0.90
    
    def __post_init__(self):
        if self.primary_tasks is None:
            self.primary_tasks = [
                "code_implementation",
                "algorithm_development",
                "code_optimization",
                "testing_strategies"
            ]
        if self.produces_artifacts is None:
            self.produces_artifacts = [
                ArtifactType.CODE,
                ArtifactType.TEST,
                ArtifactType.DOCUMENTATION
            ]

class GPT4Agent(BaseAgent):
    """GPT-4 specialized agent for code implementation and development"""
    
    def __init__(self):
        super().__init__(
            agent_id="gpt4_implementation_specialist",
            capabilities=GPT4Capability()
        )
    
    async def process_request(self, agent_input: AgentInput, context: AgentContext) -> AgentOutput:
        """Process implementation requests using GPT-4"""
        try:
            # Use real GPT-4 API for processing
            from services.real_models import call_gpt4
            
            # Create a specialized prompt for implementation tasks
            prompt = f"""You are a GPT-4 implementation specialist. Your task is to {agent_input.task_description}

Generate actual Python code with:
- Clear documentation
- Error handling
- Best practices
- Working implementations

Focus on practical, production-ready code."""

            # Call real GPT-4 API
            api_response = await call_gpt4(prompt)
            
            if api_response and not api_response.startswith("[ERROR"):
                response = f"[GPT-4 Implementation Specialist]\n\n{api_response}"
            else:
                # Fallback message if API fails
                response = f"[GPT-4 Implementation] API unavailable. Task: {agent_input.task_description}"
            
            return AgentOutput(
                success=True,
                content=response,
                agent_id=self.agent_id,
                correlation_id=agent_input.correlation_id,
                metadata={
                    "model": "gpt-4", 
                    "specialization": "implementation",
                    "api_used": bool(api_response and not api_response.startswith("[ERROR"))
                }
            )
            
        except Exception as e:
            return AgentOutput(
                success=False,
                content="",
                error_message=f"GPT-4 agent error: {str(e)}",
                agent_id=self.agent_id,
                correlation_id=agent_input.correlation_id,
            )
