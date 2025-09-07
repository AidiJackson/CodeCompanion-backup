"""
Executive Boardroom for multi-LLM decision making and request routing.
This module implements the top-level orchestration for Claude, GPT-4, and Gemini.
"""

from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import asyncio
import logging

logger = logging.getLogger(__name__)

class LLMType(Enum):
    CLAUDE = "claude"
    GPT4 = "gpt4"
    GEMINI = "gemini"

@dataclass
class ExecutiveDecision:
    """Decision made by the executive boardroom"""
    lead_llm: LLMType
    supporting_llms: List[LLMType]
    confidence: float
    reasoning: str
    estimated_complexity: str
    discussion_summary: Optional[str] = None
    collaborative_insights: Optional[List[str]] = None

class ExecutiveBoardroom:
    """
    Top-level orchestration for multi-LLM decision making.
    
    The boardroom analyzes incoming requests and decides:
    1. Which LLM should take the lead
    2. Which LLMs should provide support
    3. How to coordinate the response
    """
    
    def __init__(self):
        self.decision_history: List[ExecutiveDecision] = []
        
    async def analyze_request(self, request: str, context: Dict[str, Any]) -> ExecutiveDecision:
        """
        Analyze request and decide which LLM should lead.
        
        Args:
            request: User's request description
            context: Additional context about the request
            
        Returns:
            ExecutiveDecision with lead LLM and coordination plan
        """
        request_lower = request.lower()
        
        # Analyze request characteristics
        is_architectural = any(word in request_lower for word in [
            'architecture', 'design', 'structure', 'plan', 'strategy'
        ])
        
        is_implementation = any(word in request_lower for word in [
            'code', 'implement', 'build', 'create', 'function', 'class'
        ])
        
        is_ui_focused = any(word in request_lower for word in [
            'interface', 'ui', 'ux', 'design', 'frontend', 'visual'
        ])
        
        is_debugging = any(word in request_lower for word in [
            'fix', 'debug', 'error', 'issue', 'problem', 'bug'
        ])
        
        # Decision logic
        if is_architectural or is_debugging:
            decision = ExecutiveDecision(
                lead_llm=LLMType.CLAUDE,
                supporting_llms=[LLMType.GPT4, LLMType.GEMINI],
                confidence=0.8,
                reasoning="Claude excels at architectural thinking and debugging",
                estimated_complexity="medium"
            )
        elif is_implementation:
            decision = ExecutiveDecision(
                lead_llm=LLMType.GPT4,
                supporting_llms=[LLMType.CLAUDE, LLMType.GEMINI],
                confidence=0.9,
                reasoning="GPT-4 specialized for code implementation",
                estimated_complexity="high"
            )
        elif is_ui_focused:
            decision = ExecutiveDecision(
                lead_llm=LLMType.GEMINI,
                supporting_llms=[LLMType.CLAUDE, LLMType.GPT4],
                confidence=0.7,
                reasoning="Gemini optimized for UI/UX design",
                estimated_complexity="medium"
            )
        else:
            # Default to Claude for general requests
            decision = ExecutiveDecision(
                lead_llm=LLMType.CLAUDE,
                supporting_llms=[LLMType.GPT4],
                confidence=0.6,
                reasoning="General request - Claude as primary with GPT-4 support",
                estimated_complexity="low"
            )
        
        self.decision_history.append(decision)
        
        logger.info(f"Boardroom decision: {decision.lead_llm.value} leads with {decision.confidence} confidence")
        
        return decision
    
    async def analyze_request_collaboratively(self, request: str, context: Dict[str, Any]) -> ExecutiveDecision:
        """
        Perform collaborative analysis with multiple LLMs to make better decisions.
        
        This method simulates multi-LLM consultation by analyzing the request from 
        multiple perspectives and incorporating collaborative insights.
        
        Args:
            request: User's request description
            context: Additional context about the request
            
        Returns:
            ExecutiveDecision with collaborative analysis results
        """
        # Start with base analysis
        base_decision = await self.analyze_request(request, context)
        
        # Simulate collaborative discussion insights
        collaborative_insights = []
        discussion_points = []
        
        # Claude's perspective (architectural and reasoning focused)
        if "architecture" in request.lower() or "design" in request.lower():
            collaborative_insights.append("Strong architectural planning needed")
            discussion_points.append("Claude emphasizes system design patterns")
        
        if "debug" in request.lower() or "fix" in request.lower():
            collaborative_insights.append("Systematic debugging approach required")
            discussion_points.append("Claude suggests step-by-step error analysis")
        
        # GPT-4's perspective (implementation focused)
        if "implement" in request.lower() or "code" in request.lower():
            collaborative_insights.append("Implementation complexity analysis needed")
            discussion_points.append("GPT-4 identifies potential coding challenges")
        
        if "test" in request.lower() or "quality" in request.lower():
            collaborative_insights.append("Comprehensive testing strategy required")
            discussion_points.append("GPT-4 recommends test-driven approach")
        
        # Gemini's perspective (UI/UX and user experience focused)
        if "ui" in request.lower() or "interface" in request.lower():
            collaborative_insights.append("User experience considerations critical")
            discussion_points.append("Gemini highlights accessibility concerns")
        
        if "design" in request.lower() or "visual" in request.lower():
            collaborative_insights.append("Visual consistency and branding needed")
            discussion_points.append("Gemini suggests modern design patterns")
        
        # Cross-cutting insights
        if "performance" in request.lower():
            collaborative_insights.append("Performance optimization across all layers")
            discussion_points.append("All models agree on performance priority")
        
        if "security" in request.lower():
            collaborative_insights.append("Security-first approach recommended")
            discussion_points.append("Unanimous agreement on security measures")
        
        # Enhanced decision with collaborative elements
        enhanced_decision = ExecutiveDecision(
            lead_llm=base_decision.lead_llm,
            supporting_llms=base_decision.supporting_llms,
            confidence=min(base_decision.confidence + 0.1, 1.0),  # Slightly higher confidence from collaboration
            reasoning=base_decision.reasoning + " (Enhanced by collaborative analysis)",
            estimated_complexity=base_decision.estimated_complexity,
            discussion_summary=" | ".join(discussion_points) if discussion_points else "Standard routing analysis completed",
            collaborative_insights=collaborative_insights if collaborative_insights else ["Single-model analysis sufficient"]
        )
        
        self.decision_history.append(enhanced_decision)
        
        logger.info(f"Collaborative boardroom decision: {enhanced_decision.lead_llm.value} leads with collaborative insights: {len(collaborative_insights)} points")
        
        return enhanced_decision
    
    async def coordinate_response(self, request: str, decision: ExecutiveDecision, context: Dict[str, Any]) -> str:
        """
        Coordinate the actual response generation based on the decision.
        
        Routes through organizational hierarchy (Directors -> Managers -> Specialists)
        before delegating to appropriate LLM for final execution.
        """
        
        # First route through organizational hierarchy for strategic and tactical planning
        hierarchy_result = await self._route_through_hierarchy(request, context)
        
        # Then execute through appropriate LLM based on decision
        if decision.lead_llm == LLMType.CLAUDE:
            llm_result = await self._route_to_claude(request, context)
        elif decision.lead_llm == LLMType.GPT4:
            llm_result = await self._route_to_gpt4(request, context)
        elif decision.lead_llm == LLMType.GEMINI:
            llm_result = await self._route_to_gemini(request, context)
        else:
            llm_result = "Unknown LLM type in decision"
        
        # Combine organizational guidance with LLM execution
        return f"""
{hierarchy_result}

---

{llm_result}
"""
    
    async def _route_through_hierarchy(self, request: str, context: Dict[str, Any]) -> str:
        """Route request through organizational hierarchy for planning"""
        try:
            from core.hierarchy import get_organizational_hierarchy
            
            hierarchy = get_organizational_hierarchy()
            hierarchy_response = await hierarchy.route_request(request, context)
            
            domain = hierarchy_response["domain"]
            director_guidance = hierarchy_response["director_guidance"]
            manager_execution = hierarchy_response["manager_execution"]
            
            return f"""[Organizational Hierarchy Response]

Domain: {domain.title()}

Director Strategic Guidance:
- Approach: {director_guidance.get('strategic_approach', 'N/A')}
- Research Insights: {', '.join(director_guidance.get('research_insights', ['N/A']))}
- Requirements: {', '.join(director_guidance.get(f'{domain}_requirements', []))}

Manager Tactical Execution:
- Approach: {manager_execution.get('execution_approach', 'N/A')} 
- Specialist Created: {manager_execution.get('specialist_created', 'N/A')}
- Active Specialists: {manager_execution.get('specialist_count', 0)}
"""
        except Exception as e:
            logger.error(f"Error routing through hierarchy: {e}")
            return f"[Hierarchy Routing Error] {str(e)}"
    
    async def _route_to_claude(self, request: str, context: Dict[str, Any]) -> str:
        """Route request to Claude agent"""
        from agents.claude_agent import ClaudeAgent
        from agents.base_agent import AgentContext
        from schemas.artifacts import AgentInput
        
        claude = ClaudeAgent()
        
        agent_context = AgentContext(
            session_id=context.get('session_id', 'boardroom'),
            request_id=context.get('request_id', 'req_boardroom'),
            user_preferences=context.get('user_preferences', {}),
            environment_capabilities=context.get('environment_capabilities', {}),
            previous_outputs=[],
            current_workspace=context.get('workspace', '.')
        )
        
        agent_input = AgentInput(
            task_description=request,
            correlation_id=agent_context.request_id
        )
        
        result = await claude.execute_with_context(agent_input, agent_context)
        
        if result.success:
            return f"[Claude Executive] {result.content}"
        else:
            return f"[Claude Executive] Error: {result.error_message}"
    
    async def _route_to_gpt4(self, request: str, context: Dict[str, Any]) -> str:
        """Route request to GPT-4 agent (placeholder for now)"""
        return f"[GPT-4 Executive] I would handle this implementation request: {request}"
    
    async def _route_to_gemini(self, request: str, context: Dict[str, Any]) -> str:
        """Route request to Gemini agent (placeholder for now)"""
        return f"[Gemini Executive] I would handle this UI/UX request: {request}"
    
    def get_decision_summary(self) -> Dict[str, Any]:
        """Get summary of recent decisions for analysis"""
        if not self.decision_history:
            return {"total_decisions": 0}
        
        recent_decisions = self.decision_history[-10:]  # Last 10 decisions
        
        llm_usage = {}
        for decision in recent_decisions:
            llm = decision.lead_llm.value
            llm_usage[llm] = llm_usage.get(llm, 0) + 1
        
        avg_confidence = sum(d.confidence for d in recent_decisions) / len(recent_decisions)
        
        return {
            "total_decisions": len(self.decision_history),
            "recent_llm_usage": llm_usage,
            "average_confidence": avg_confidence,
            "last_decision": recent_decisions[-1].__dict__ if recent_decisions else None
        }

# Global boardroom instance
_executive_boardroom: Optional[ExecutiveBoardroom] = None

def get_executive_boardroom() -> ExecutiveBoardroom:
    """Get or create the executive boardroom instance"""
    global _executive_boardroom
    if _executive_boardroom is None:
        _executive_boardroom = ExecutiveBoardroom()
    return _executive_boardroom
