"""
Organizational hierarchy implementation with Directors and Managers.

This module implements the three-tier organizational structure:
1. Executive Tier (existing Boardroom)
2. Director Tier (strategic domain oversight)
3. Manager Tier (tactical execution with dynamic agent creation)
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Type
from dataclasses import dataclass
from enum import Enum
import asyncio
import logging

from agents.base_agent import BaseAgent, AgentCapability, AgentContext
from schemas.artifacts import AgentInput, AgentOutput

logger = logging.getLogger(__name__)

class HierarchyLevel(Enum):
    DIRECTOR = "director"
    MANAGER = "manager"

@dataclass
class WebSearchResult:
    """Results from web search intelligence"""
    query: str
    findings: List[str]
    citations: List[str]
    confidence: float

class BaseHierarchyMember(ABC):
    """Base class for hierarchy members with web search intelligence"""
    
    def __init__(self, 
                 member_id: str, 
                 title: str,
                 domain: str,
                 authority: List[str],
                 level: HierarchyLevel):
        self.member_id = member_id
        self.title = title
        self.domain = domain
        self.authority = authority
        self.level = level
        self.web_search_history: List[WebSearchResult] = []
        
    @abstractmethod
    async def process_request(self, request: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Process request within member's domain"""
        pass
    
    async def research_best_practices(self, query: str) -> WebSearchResult:
        """Research current best practices via web search"""
        # This would integrate with WebSearch tool
        # For now, return mock structure
        result = WebSearchResult(
            query=query,
            findings=[f"Best practice research for: {query}"],
            citations=[f"https://example.com/research/{query.lower().replace(' ', '-')}"],
            confidence=0.8
        )
        self.web_search_history.append(result)
        return result

# DIRECTOR TIER CLASSES

class EngineeringDirector(BaseHierarchyMember):
    """Director of Implementation Excellence"""
    
    def __init__(self):
        super().__init__(
            member_id="eng_director",
            title="Engineering Director - Implementation Excellence",
            domain="Code quality, development processes, technical execution",
            authority=[
                "Direct implementation oversight",
                "Code review authority", 
                "Development standards",
                "Technical execution"
            ],
            level=HierarchyLevel.DIRECTOR
        )
    
    async def process_request(self, request: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Process engineering-focused requests"""
        
        # Research current development practices
        research = await self.research_best_practices(f"development practices {request}")
        
        return {
            "director_type": "engineering",
            "strategic_approach": "Implementation excellence with current best practices",
            "research_insights": research.findings,
            "recommended_manager": "engineering_manager",
            "quality_requirements": [
                "Code review mandatory",
                "Testing strategy required",
                "Performance optimization considered"
            ]
        }

class ProductDirector(BaseHierarchyMember):
    """Director of Feature Strategy"""
    
    def __init__(self):
        super().__init__(
            member_id="product_director", 
            title="Product Director - Feature Strategy",
            domain="Product roadmap, feature prioritization, user requirements",
            authority=[
                "Feature decisions",
                "Product strategy", 
                "Requirement analysis",
                "Market positioning"
            ],
            level=HierarchyLevel.DIRECTOR
        )
    
    async def process_request(self, request: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Process product-focused requests"""
        
        # Research market trends and user behavior
        research = await self.research_best_practices(f"product management trends {request}")
        
        return {
            "director_type": "product",
            "strategic_approach": "Feature strategy with market intelligence",
            "research_insights": research.findings,
            "recommended_manager": "product_manager",
            "feature_requirements": [
                "User research validation",
                "Market analysis required",
                "Success metrics defined"
            ]
        }

class OperationsDirector(BaseHierarchyMember):
    """Director of System Reliability"""
    
    def __init__(self):
        super().__init__(
            member_id="ops_director",
            title="Operations Director - System Reliability", 
            domain="Infrastructure, deployment, monitoring, system performance",
            authority=[
                "Infrastructure decisions",
                "Deployment processes",
                "System optimization",
                "Security oversight"
            ],
            level=HierarchyLevel.DIRECTOR
        )
    
    async def process_request(self, request: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Process operations-focused requests"""
        
        # Research DevOps and infrastructure practices
        research = await self.research_best_practices(f"DevOps infrastructure practices {request}")
        
        return {
            "director_type": "operations",
            "strategic_approach": "System reliability with operational excellence", 
            "research_insights": research.findings,
            "recommended_manager": "operations_manager",
            "operational_requirements": [
                "Infrastructure as code",
                "Monitoring and alerting",
                "Security compliance"
            ]
        }

# MANAGER TIER CLASSES WITH DYNAMIC AGENT CREATION

class SpecialistAgentSpec:
    """Specification for dynamically created specialist agents"""
    
    def __init__(self,
                 agent_type: str,
                 expertise: List[str], 
                 protocols: List[str],
                 success_criteria: List[str]):
        self.agent_type = agent_type
        self.expertise = expertise
        self.protocols = protocols 
        self.success_criteria = success_criteria

class BaseManager(BaseHierarchyMember):
    """Base manager class with dynamic agent creation"""
    
    def __init__(self, manager_id: str, title: str, domain: str, authority: List[str]):
        super().__init__(manager_id, title, domain, authority, HierarchyLevel.MANAGER)
        self.created_agents: Dict[str, BaseAgent] = {}
        self.specialist_specs: List[SpecialistAgentSpec] = []
    
    async def create_specialist_agent(self, 
                                    spec: SpecialistAgentSpec,
                                    context: Dict[str, Any]) -> str:
        """Create a specialist agent based on specification"""
        
        # Research best practices for this specialist type
        research = await self.research_best_practices(f"{spec.agent_type} best practices")
        
        # Create agent capability definition
        capability = type('SpecialistCapability', (), {
            'agent_type': spec.agent_type,
            'model_type': 'claude',  # Default to Claude for now
            'primary_tasks': spec.expertise,
            'produces_artifacts': [],
            'avg_processing_time_minutes': 5.0,
            'quality_score': 0.9,
            'reliability_score': 0.85
        })()
        
        # Create the specialist agent (would need proper factory)
        agent_id = f"{self.member_id}_{spec.agent_type}_{len(self.created_agents)}"
        
        # Create specialist using factory
        from agents.specialist_factory import get_specialist_factory, SpecialistType
        
        factory = get_specialist_factory()
        
        # Map spec types to factory types
        type_mapping = {
            'debugging_specialist': SpecialistType.DEBUGGING,
            'testing_specialist': SpecialistType.TESTING,
            'user_research_specialist': SpecialistType.USER_RESEARCH,
            'monitoring_specialist': SpecialistType.MONITORING
        }
        
        if spec.agent_type in type_mapping:
            # Create enhanced specialist that can actually perform code operations
            specialist = factory.create_enhanced_specialist(type_mapping[spec.agent_type], agent_id)
        else:
            # Create custom specialist for unknown types
            specialist = factory.create_custom_specialist(
                agent_id=agent_id,
                agent_type=spec.agent_type,
                primary_tasks=spec.expertise,
                produces_artifacts=[]
            )
        
        self.created_agents[agent_id] = specialist
        self.specialist_specs.append(spec)
        
        logger.info(f"Created specialist agent {agent_id} of type {spec.agent_type}")
        return agent_id

class EngineeringManager(BaseManager):
    """Manager with tactical execution authority for engineering"""
    
    def __init__(self):
        super().__init__(
            manager_id="eng_manager",
            title="Engineering Manager - Tactical Execution Authority",
            domain="Advanced technical implementation and debugging methodologies",
            authority=[
                "Tactical execution oversight",
                "Dynamic specialist agent creation", 
                "Direct task management",
                "Code quality enforcement"
            ]
        )
    
    async def process_request(self, request: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Process engineering execution requests with specialist creation"""
        
        # Analyze technical challenge
        if "debug" in request.lower() or "fix" in request.lower():
            spec = SpecialistAgentSpec(
                agent_type="debugging_specialist",
                expertise=["systematic debugging", "error analysis", "root cause investigation"],
                protocols=["step-by-step analysis", "reproduce errors", "validate fixes"],
                success_criteria=["error resolved", "no regressions", "code quality maintained"]
            )
            agent_id = await self.create_specialist_agent(spec, context)
            
        elif "test" in request.lower():
            spec = SpecialistAgentSpec(
                agent_type="testing_specialist", 
                expertise=["test strategy", "test automation", "quality assurance"],
                protocols=["comprehensive test coverage", "automated testing", "regression prevention"],
                success_criteria=["tests pass", "coverage requirements met", "CI/CD integration"]
            )
            agent_id = await self.create_specialist_agent(spec, context)
            
        else:
            # Default implementation specialist
            spec = SpecialistAgentSpec(
                agent_type="implementation_specialist",
                expertise=["code implementation", "architecture design", "best practices"], 
                protocols=["clean code principles", "design patterns", "performance optimization"],
                success_criteria=["functionality complete", "code review passed", "documentation updated"]
            )
            agent_id = await self.create_specialist_agent(spec, context)
        
        return {
            "manager_type": "engineering",
            "execution_approach": "Tactical implementation with specialist agents",
            "specialist_created": agent_id,
            "specialist_count": len(self.created_agents)
        }

class ProductManager(BaseManager):
    """Manager with feature execution authority"""
    
    def __init__(self):
        super().__init__(
            manager_id="product_manager",
            title="Product Manager - Feature Execution Authority", 
            domain="Advanced product development and user experience methodologies",
            authority=[
                "Feature execution oversight",
                "Dynamic specialist agent creation",
                "Direct feature management", 
                "Product quality enforcement"
            ]
        )
    
    async def process_request(self, request: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Process product execution requests with specialist creation"""
        
        # Create appropriate specialist based on request
        if "user" in request.lower() or "research" in request.lower():
            spec = SpecialistAgentSpec(
                agent_type="user_research_specialist",
                expertise=["user interviews", "behavior analysis", "requirement gathering"],
                protocols=["user-centered design", "data-driven decisions", "iterative validation"],
                success_criteria=["user needs identified", "requirements validated", "acceptance criteria defined"]
            )
        elif "ux" in request.lower() or "interface" in request.lower():
            spec = SpecialistAgentSpec(
                agent_type="ux_analysis_specialist",
                expertise=["user experience design", "interface optimization", "accessibility"],
                protocols=["usability testing", "design consistency", "accessibility compliance"],
                success_criteria=["usability improved", "design standards met", "user feedback positive"]
            )
        else:
            spec = SpecialistAgentSpec(
                agent_type="feature_specialist",
                expertise=["feature development", "product strategy", "market analysis"],
                protocols=["agile development", "user story mapping", "feature flagging"],
                success_criteria=["feature delivered", "user value demonstrated", "metrics improved"]
            )
        
        agent_id = await self.create_specialist_agent(spec, context)
        
        return {
            "manager_type": "product", 
            "execution_approach": "Feature development with user-centered specialists",
            "specialist_created": agent_id,
            "specialist_count": len(self.created_agents)
        }

class OperationsManager(BaseManager):
    """Manager with infrastructure execution authority"""
    
    def __init__(self):
        super().__init__(
            manager_id="ops_manager",
            title="Operations Manager - Infrastructure Execution Authority",
            domain="Advanced infrastructure management and system reliability methodologies", 
            authority=[
                "Infrastructure execution oversight",
                "Dynamic specialist agent creation",
                "Direct system management",
                "Infrastructure quality enforcement"
            ]
        )
    
    async def process_request(self, request: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Process operations execution requests with specialist creation"""
        
        # Create appropriate specialist based on request
        if "monitor" in request.lower() or "alert" in request.lower():
            spec = SpecialistAgentSpec(
                agent_type="monitoring_specialist",
                expertise=["system monitoring", "alerting", "performance analysis"],
                protocols=["proactive monitoring", "incident response", "root cause analysis"],
                success_criteria=["monitoring configured", "alerts functioning", "SLA maintained"]
            )
        elif "deploy" in request.lower() or "release" in request.lower():
            spec = SpecialistAgentSpec(
                agent_type="deployment_specialist", 
                expertise=["CI/CD pipelines", "deployment automation", "release management"],
                protocols=["automated deployment", "rollback capability", "zero-downtime releases"],
                success_criteria=["deployment successful", "no downtime", "rollback tested"]
            )
        elif "security" in request.lower():
            spec = SpecialistAgentSpec(
                agent_type="security_specialist",
                expertise=["security analysis", "vulnerability assessment", "compliance"],
                protocols=["security-first approach", "regular audits", "compliance monitoring"],
                success_criteria=["security validated", "vulnerabilities addressed", "compliance maintained"]
            )
        else:
            spec = SpecialistAgentSpec(
                agent_type="infrastructure_specialist",
                expertise=["infrastructure management", "system optimization", "capacity planning"],
                protocols=["infrastructure as code", "automated scaling", "performance optimization"],
                success_criteria=["infrastructure optimized", "performance targets met", "costs controlled"]
            )
        
        agent_id = await self.create_specialist_agent(spec, context)
        
        return {
            "manager_type": "operations",
            "execution_approach": "Infrastructure management with specialized operational agents", 
            "specialist_created": agent_id,
            "specialist_count": len(self.created_agents)
        }

# HIERARCHY COORDINATION CLASS

class OrganizationalHierarchy:
    """Coordinates the complete organizational hierarchy"""
    
    def __init__(self):
        self.directors = {
            "engineering": EngineeringDirector(),
            "product": ProductDirector(), 
            "operations": OperationsDirector()
        }
        
        self.managers = {
            "engineering": EngineeringManager(),
            "product": ProductManager(),
            "operations": OperationsManager() 
        }
    
    async def route_request(self, request: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Route request through organizational hierarchy"""
        
        # Determine domain based on request analysis
        domain = self._analyze_request_domain(request)
        
        # Get director strategic guidance
        director = self.directors[domain]
        director_response = await director.process_request(request, context)
        
        # Get manager execution plan
        manager = self.managers[domain]
        manager_response = await manager.process_request(request, context)
        
        return {
            "domain": domain,
            "director_guidance": director_response,
            "manager_execution": manager_response,
            "hierarchy_coordination": f"Request routed through {domain} hierarchy"
        }
    
    def _analyze_request_domain(self, request: str) -> str:
        """Analyze request to determine appropriate domain"""
        request_lower = request.lower()
        
        # Engineering domain indicators (higher priority - check first)
        if any(word in request_lower for word in [
            'code', 'implement', 'build', 'create', 'debug', 'fix', 'test', 'development',
            'system', 'api', 'function', 'class', 'module', 'authentication', 'database'
        ]):
            return "engineering"
        
        # Operations domain indicators  
        elif any(word in request_lower for word in [
            'deploy', 'infrastructure', 'monitor', 'security', 'performance', 'server',
            'production', 'staging', 'ci/cd', 'pipeline'
        ]):
            return "operations"
        
        # Product domain indicators (more specific to avoid conflicts)
        elif any(phrase in request_lower for phrase in [
            'user research', 'user experience', 'user interface', 'ux design', 'ui design',
            'product strategy', 'market research', 'user feedback', 'requirements gathering'
        ]):
            return "product"
        
        # Default to engineering for general technical requests
        return "engineering"

# Global hierarchy instance
_organizational_hierarchy: Optional[OrganizationalHierarchy] = None

def get_organizational_hierarchy() -> OrganizationalHierarchy:
    """Get or create the organizational hierarchy instance"""
    global _organizational_hierarchy
    if _organizational_hierarchy is None:
        _organizational_hierarchy = OrganizationalHierarchy()
    return _organizational_hierarchy