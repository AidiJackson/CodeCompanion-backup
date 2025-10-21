"""
Base agent architecture with structured I/O contracts.

Defines standardized input/output interfaces, capability declarations,
and common agent behaviors for consistent multi-agent coordination.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Protocol
from dataclasses import dataclass
import logging
from datetime import datetime
from enum import Enum

from core.shell_integration import SafeShellExecutor, get_shell_executor
from schemas.artifacts import AgentInput, AgentOutput, ArtifactType


logger = logging.getLogger(__name__)


class AgentType(str, Enum):
    """Agent type enumeration"""
    CODE_GENERATOR = "code_generator"
    PROJECT_MANAGER = "project_manager"
    DEBUGGER = "debugger"
    UI_DESIGNER = "ui_designer"
    TEST_WRITER = "test_writer"

class AgentCapability(Protocol):
    agent_type: str
    model_type: str
    primary_tasks: Optional[List[str]]
    produces_artifacts: Optional[List[ArtifactType]]
    avg_processing_time_minutes: float
    quality_score: float
    reliability_score: float

@dataclass
class AgentContext:
    session_id: str
    request_id: str
    user_preferences: Dict[str, Any]
    environment_capabilities: Dict[str, Any]
    previous_outputs: List[AgentOutput]
    current_workspace: str

class BaseAgent(ABC):
    def __init__(self,
                 agent_id: str,
                 capabilities: AgentCapability,
                 shell_executor: Optional[SafeShellExecutor] = None):
        self.agent_id = agent_id
        self.capabilities = capabilities
        self.shell_executor = shell_executor or get_shell_executor()
        self.execution_history: List[Dict[str, Any]] = []
        self.current_context: Optional[AgentContext] = None

    @abstractmethod
    async def process_request(self,
                            agent_input: AgentInput,
                            context: AgentContext) -> AgentOutput:
        pass
    
    async def execute_with_context(self,
                                 agent_input: AgentInput,
                                 context: AgentContext) -> AgentOutput:
        start_time = datetime.now()
        self.current_context = context
        
        try:
            if not self._validate_input(agent_input):
                raise ValueError(f"Invalid input for agent {self.agent_id}")
            
            if not self._check_environment_compatibility():
                return AgentOutput(
                    success=False,
                    content="",
                    error_message="Environment not compatible with agent requirements",
                    agent_id=self.agent_id,
                    correlation_id=agent_input.correlation_id,
                    execution_time_seconds=0.0,
                )
            
            result = await self.process_request(agent_input, context)
            execution_time = (datetime.now() - start_time).total_seconds()
            result.execution_time_seconds = execution_time
            
            return result
            
        except Exception as e:
            logger.error(f"Agent {self.agent_id} failed: {str(e)}")
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return AgentOutput(
                success=False,
                content="",
                error_message=f"Agent execution failed: {str(e)}",
                agent_id=self.agent_id,
                correlation_id=agent_input.correlation_id,
                execution_time_seconds=execution_time,
            )
    
    def _validate_input(self, agent_input: AgentInput) -> bool:
        required_fields = ['task_description', 'correlation_id']
        return all(hasattr(agent_input, field) for field in required_fields)
    
    def _check_environment_compatibility(self) -> bool:
        if not self.current_context:
            return False
        
        env_caps = self.current_context.environment_capabilities
        
        if self.capabilities.primary_tasks and 'write_files' in self.capabilities.primary_tasks:
            if not env_caps.get('capabilities', {}).get('write_files', False):
                return False
        
        return True
