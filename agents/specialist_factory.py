"""
Dynamic specialist agent factory for creating task-specific agents.

This module provides the infrastructure for managers to create specialized agents
tailored to specific technical, product, or operational challenges.
"""

from typing import Dict, List, Any, Optional, Type
from dataclasses import dataclass
from enum import Enum
import logging

from agents.base_agent import BaseAgent, AgentCapability, AgentContext
from schemas.artifacts import AgentInput, AgentOutput, ArtifactType

logger = logging.getLogger(__name__)

class SpecialistType(Enum):
    """Types of specialist agents that can be created"""
    
    # Engineering specialists
    DEBUGGING = "debugging_specialist"
    TESTING = "testing_specialist" 
    OPTIMIZATION = "optimization_specialist"
    SECURITY_ANALYSIS = "security_analysis_specialist"
    CODE_REVIEW = "code_review_specialist"
    
    # Product specialists
    USER_RESEARCH = "user_research_specialist"
    UX_ANALYSIS = "ux_analysis_specialist"
    FEATURE_TESTING = "feature_testing_specialist"
    MARKET_RESEARCH = "market_research_specialist"
    
    # Operations specialists
    MONITORING = "monitoring_specialist"
    DEPLOYMENT = "deployment_specialist"
    SECURITY_OPERATIONS = "security_operations_specialist"
    PERFORMANCE = "performance_specialist"
    INFRASTRUCTURE = "infrastructure_specialist"

@dataclass
class SpecialistCapability:
    """Capability definition for specialist agents"""
    agent_type: str
    model_type: str = "claude"
    primary_tasks: List[str] = None
    produces_artifacts: List[ArtifactType] = None
    avg_processing_time_minutes: float = 5.0
    quality_score: float = 0.9
    reliability_score: float = 0.85
    
    def __post_init__(self):
        if self.primary_tasks is None:
            self.primary_tasks = []
        if self.produces_artifacts is None:
            self.produces_artifacts = []

class DebuggingSpecialist(BaseAgent):
    """Specialist agent for debugging and error resolution"""
    
    def __init__(self, agent_id: str):
        capability = SpecialistCapability(
            agent_type="debugging_specialist",
            primary_tasks=[
                "systematic_debugging",
                "error_analysis", 
                "root_cause_investigation",
                "fix_validation"
            ],
            produces_artifacts=[ArtifactType.CODE, ArtifactType.DOCUMENTATION]
        )
        super().__init__(agent_id, capability)
    
    async def process_request(self, agent_input: AgentInput, context: AgentContext) -> AgentOutput:
        """Process debugging request with systematic approach"""
        
        task = agent_input.task_description
        
        # Systematic debugging approach
        debugging_steps = [
            "1. Reproduce the issue",
            "2. Analyze error messages and stack traces",
            "3. Identify root cause through systematic elimination", 
            "4. Implement targeted fix",
            "5. Validate fix and test for regressions"
        ]
        
        result_content = f"""
[Debugging Specialist Analysis]

Task: {task}

Systematic Debugging Protocol:
{chr(10).join(debugging_steps)}

Analysis: This debugging specialist would systematically work through the issue,
focusing on reproducibility and root cause analysis before implementing fixes.

Deliverables:
- Error analysis report
- Root cause identification
- Targeted fix implementation
- Regression test validation
"""
        
        return AgentOutput(
            success=True,
            content=result_content,
            agent_id=self.agent_id,
            correlation_id=agent_input.correlation_id,
            execution_time_seconds=2.0
        )

class TestingSpecialist(BaseAgent):
    """Specialist agent for testing strategy and implementation"""
    
    def __init__(self, agent_id: str):
        capability = SpecialistCapability(
            agent_type="testing_specialist",
            primary_tasks=[
                "test_strategy_design",
                "test_automation",
                "coverage_analysis",
                "quality_assurance"
            ],
            produces_artifacts=[ArtifactType.CODE, ArtifactType.DOCUMENTATION]
        )
        super().__init__(agent_id, capability)
    
    async def process_request(self, agent_input: AgentInput, context: AgentContext) -> AgentOutput:
        """Process testing request with comprehensive strategy"""
        
        task = agent_input.task_description
        
        testing_strategy = [
            "1. Analyze testing requirements and coverage needs",
            "2. Design comprehensive test suite (unit, integration, e2e)",
            "3. Implement automated testing infrastructure",
            "4. Establish CI/CD integration", 
            "5. Monitor test coverage and quality metrics"
        ]
        
        result_content = f"""
[Testing Specialist Strategy]

Task: {task}

Comprehensive Testing Approach:
{chr(10).join(testing_strategy)}

Testing Deliverables:
- Test strategy document
- Automated test suite implementation
- Coverage analysis and reporting
- CI/CD pipeline integration
- Quality assurance protocols
"""
        
        return AgentOutput(
            success=True,
            content=result_content,
            agent_id=self.agent_id,
            correlation_id=agent_input.correlation_id,
            execution_time_seconds=2.0
        )

class UserResearchSpecialist(BaseAgent):
    """Specialist agent for user research and behavior analysis"""
    
    def __init__(self, agent_id: str):
        capability = SpecialistCapability(
            agent_type="user_research_specialist",
            primary_tasks=[
                "user_interviews",
                "behavior_analysis", 
                "requirement_gathering",
                "user_persona_development"
            ],
            produces_artifacts=[ArtifactType.DOCUMENTATION, ArtifactType.DEBUG_REPORT]
        )
        super().__init__(agent_id, capability)
    
    async def process_request(self, agent_input: AgentInput, context: AgentContext) -> AgentOutput:
        """Process user research request with data-driven approach"""
        
        task = agent_input.task_description
        
        research_methodology = [
            "1. Define research objectives and success metrics",
            "2. Conduct user interviews and surveys",
            "3. Analyze user behavior patterns and pain points",
            "4. Develop user personas and journey maps",
            "5. Generate actionable insights and recommendations"
        ]
        
        result_content = f"""
[User Research Specialist Analysis]

Task: {task}

User-Centered Research Methodology:
{chr(10).join(research_methodology)}

Research Deliverables:
- User research findings report
- User personas and journey maps
- Behavior analysis insights
- Feature requirements validation
- Actionable design recommendations
"""
        
        return AgentOutput(
            success=True,
            content=result_content,
            agent_id=self.agent_id,
            correlation_id=agent_input.correlation_id,
            execution_time_seconds=2.0
        )

class MonitoringSpecialist(BaseAgent):
    """Specialist agent for system monitoring and alerting"""
    
    def __init__(self, agent_id: str):
        capability = SpecialistCapability(
            agent_type="monitoring_specialist",
            primary_tasks=[
                "system_monitoring_setup",
                "alerting_configuration",
                "performance_analysis", 
                "incident_response"
            ],
            produces_artifacts=[ArtifactType.CONFIGURATION, ArtifactType.DOCUMENTATION]
        )
        super().__init__(agent_id, capability)
    
    async def process_request(self, agent_input: AgentInput, context: AgentContext) -> AgentOutput:
        """Process monitoring request with proactive approach"""
        
        task = agent_input.task_description
        
        monitoring_strategy = [
            "1. Design comprehensive monitoring architecture",
            "2. Configure proactive alerting and thresholds",
            "3. Implement performance metrics collection",
            "4. Establish incident response procedures",
            "5. Create monitoring dashboards and reporting"
        ]
        
        result_content = f"""
[Monitoring Specialist Implementation]

Task: {task}

Proactive Monitoring Strategy:
{chr(10).join(monitoring_strategy)}

Monitoring Deliverables:
- Monitoring architecture design
- Alert configuration and thresholds
- Performance metrics dashboard
- Incident response playbooks
- SLA monitoring and reporting
"""
        
        return AgentOutput(
            success=True,
            content=result_content,
            agent_id=self.agent_id,
            correlation_id=agent_input.correlation_id,
            execution_time_seconds=2.0
        )

class SpecialistAgentFactory:
    """Factory for creating specialized agents dynamically"""
    
    SPECIALIST_CLASSES: Dict[SpecialistType, Type[BaseAgent]] = {
        SpecialistType.DEBUGGING: DebuggingSpecialist,
        SpecialistType.TESTING: TestingSpecialist,
        SpecialistType.USER_RESEARCH: UserResearchSpecialist, 
        SpecialistType.MONITORING: MonitoringSpecialist,
    }
    
    # Enhanced specialist classes that can perform actual code operations
    ENHANCED_SPECIALIST_CLASSES: Dict[SpecialistType, Type[BaseAgent]] = {}
    
    @classmethod
    def _load_enhanced_specialists(cls):
        """Dynamically load enhanced specialists"""
        if not cls.ENHANCED_SPECIALIST_CLASSES:
            try:
                from agents.enhanced_specialists import (
                    EnhancedDebuggingSpecialist,
                    EnhancedImplementationSpecialist, 
                    EnhancedTestingSpecialist
                )
                
                cls.ENHANCED_SPECIALIST_CLASSES = {
                    SpecialistType.DEBUGGING: EnhancedDebuggingSpecialist,
                    SpecialistType.TESTING: EnhancedTestingSpecialist,
                    SpecialistType.USER_RESEARCH: UserResearchSpecialist,  # Use basic for now
                    SpecialistType.MONITORING: MonitoringSpecialist,  # Use basic for now
                    # New enhanced types
                    SpecialistType.OPTIMIZATION: EnhancedImplementationSpecialist,  # For code optimization
                    SpecialistType.CODE_REVIEW: EnhancedImplementationSpecialist,   # For code review
                }
            except ImportError as e:
                logger.warning(f"Enhanced specialists not available: {e}")
                cls.ENHANCED_SPECIALIST_CLASSES = cls.SPECIALIST_CLASSES
    
    @classmethod
    def create_specialist(cls, 
                         specialist_type: SpecialistType,
                         agent_id: str,
                         custom_config: Optional[Dict[str, Any]] = None,
                         use_enhanced: bool = True) -> BaseAgent:
        """Create a specialist agent of the specified type"""
        
        # Load enhanced specialists if requested
        if use_enhanced:
            cls._load_enhanced_specialists()
            specialist_classes = cls.ENHANCED_SPECIALIST_CLASSES
        else:
            specialist_classes = cls.SPECIALIST_CLASSES
        
        if specialist_type not in specialist_classes:
            raise ValueError(f"Unknown specialist type: {specialist_type}")
        
        specialist_class = specialist_classes[specialist_type]
        specialist = specialist_class(agent_id)
        
        # Apply custom configuration if provided
        if custom_config:
            cls._apply_custom_config(specialist, custom_config)
        
        enhancement_note = " (enhanced)" if use_enhanced else ""
        logger.info(f"Created specialist agent {agent_id} of type {specialist_type.value}{enhancement_note}")
        return specialist
    
    @classmethod 
    def create_enhanced_specialist(cls,
                                  specialist_type: SpecialistType,
                                  agent_id: str,
                                  custom_config: Optional[Dict[str, Any]] = None) -> BaseAgent:
        """Create an enhanced specialist that can perform actual code operations"""
        return cls.create_specialist(specialist_type, agent_id, custom_config, use_enhanced=True)
    
    @classmethod
    def create_custom_specialist(cls,
                               agent_id: str,
                               agent_type: str,
                               primary_tasks: List[str],
                               produces_artifacts: List[ArtifactType] = None,
                               custom_config: Optional[Dict[str, Any]] = None) -> BaseAgent:
        """Create a custom specialist with specific capabilities"""
        
        if produces_artifacts is None:
            produces_artifacts = []
        
        capability = SpecialistCapability(
            agent_type=agent_type,
            primary_tasks=primary_tasks,
            produces_artifacts=produces_artifacts
        )
        
        # Create generic specialist agent
        class CustomSpecialist(BaseAgent):
            async def process_request(self, agent_input: AgentInput, context: AgentContext) -> AgentOutput:
                return AgentOutput(
                    success=True,
                    content=f"[Custom {agent_type}] Processing: {agent_input.task_description}",
                    agent_id=self.agent_id,
                    correlation_id=agent_input.correlation_id,
                    execution_time_seconds=1.0
                )
        
        specialist = CustomSpecialist(agent_id, capability)
        
        if custom_config:
            cls._apply_custom_config(specialist, custom_config)
            
        logger.info(f"Created custom specialist agent {agent_id} of type {agent_type}")
        return specialist
    
    @classmethod
    def _apply_custom_config(cls, agent: BaseAgent, config: Dict[str, Any]):
        """Apply custom configuration to specialist agent"""
        
        for key, value in config.items():
            if hasattr(agent, key):
                setattr(agent, key, value)
            elif hasattr(agent.capabilities, key):
                setattr(agent.capabilities, key, value)
    
    @classmethod
    def get_available_specialists(cls) -> List[str]:
        """Get list of available specialist types"""
        return [specialist_type.value for specialist_type in cls.SPECIALIST_CLASSES.keys()]
    
    @classmethod
    def get_specialist_info(cls, specialist_type: SpecialistType) -> Dict[str, Any]:
        """Get information about a specialist type"""
        
        if specialist_type not in cls.SPECIALIST_CLASSES:
            return {}
        
        # Create temporary instance to get capability info
        temp_id = f"temp_{specialist_type.value}"
        temp_specialist = cls.create_specialist(specialist_type, temp_id)
        
        return {
            "type": specialist_type.value,
            "primary_tasks": temp_specialist.capabilities.primary_tasks,
            "produces_artifacts": [artifact.value for artifact in temp_specialist.capabilities.produces_artifacts],
            "quality_score": temp_specialist.capabilities.quality_score,
            "reliability_score": temp_specialist.capabilities.reliability_score
        }

# Global factory instance
_specialist_factory: Optional[SpecialistAgentFactory] = None

def get_specialist_factory() -> SpecialistAgentFactory:
    """Get the specialist agent factory instance"""
    global _specialist_factory
    if _specialist_factory is None:
        _specialist_factory = SpecialistAgentFactory()
    return _specialist_factory