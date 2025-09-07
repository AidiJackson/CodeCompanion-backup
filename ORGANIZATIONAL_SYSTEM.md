# Organizational Hierarchy System

## Overview

The system now implements a complete three-tier organizational structure:

```
Executive Boardroom (LLM Routing)
    ↓
Directors (Strategic Domain Oversight)  
    ↓
Managers (Tactical Execution with Dynamic Agent Creation)
    ↓
Specialists (Task-Specific Agents)
```

## How It Works

### 1. Executive Boardroom (`core/boardroom.py`)
- Analyzes incoming requests and decides which LLM should lead
- Routes requests through organizational hierarchy before LLM execution
- Combines strategic guidance with LLM implementation

### 2. Directors (`core/hierarchy.py`)
- **Engineering Director**: Implementation excellence, code quality
- **Product Director**: Feature strategy, user requirements  
- **Operations Director**: System reliability, infrastructure

Each Director:
- Provides strategic domain expertise
- Conducts web search research for best practices
- Recommends appropriate managers for execution

### 3. Managers (`core/hierarchy.py`)
- **Engineering Manager**: Creates debugging, testing, optimization specialists
- **Product Manager**: Creates user research, UX analysis specialists
- **Operations Manager**: Creates monitoring, deployment, security specialists

Each Manager:
- Provides tactical execution authority
- **Dynamically creates specialist agents** tailored to specific challenges
- Coordinates implementation through specialists

### 4. Specialist Agents (`agents/specialist_factory.py`)
- **SpecialistAgentFactory**: Creates specialized agents on-demand
- Pre-built specialists: Debugging, Testing, User Research, Monitoring
- Custom specialist creation for unique challenges

## Usage Examples

### Basic Request Processing
```python
from core.boardroom import get_executive_boardroom

async def process_request():
    boardroom = get_executive_boardroom()
    
    request = "Fix authentication bug causing login failures"
    context = {
        'session_id': 'user_session',
        'workspace': '.',
        'environment_capabilities': {'capabilities': {'write_files': True}}
    }
    
    # 1. Executive decision making
    decision = await boardroom.analyze_request_collaboratively(request, context)
    
    # 2. Full organizational coordination
    response = await boardroom.coordinate_response(request, decision, context)
    
    print(response)
```

### Direct Hierarchy Usage
```python
from core.hierarchy import get_organizational_hierarchy

async def use_hierarchy():
    hierarchy = get_organizational_hierarchy()
    
    request = "Set up monitoring for production deployment"
    context = {'project': 'my-app'}
    
    response = await hierarchy.route_request(request, context)
    
    print(f"Domain: {response['domain']}")
    print(f"Director guidance: {response['director_guidance']}")
    print(f"Manager execution: {response['manager_execution']}")
```

### Creating Custom Specialists
```python
from agents.specialist_factory import get_specialist_factory, SpecialistType

def create_specialists():
    factory = get_specialist_factory()
    
    # Create pre-defined specialist
    debug_agent = factory.create_specialist(
        SpecialistType.DEBUGGING, 
        "debug_agent_001"
    )
    
    # Create custom specialist
    custom_agent = factory.create_custom_specialist(
        agent_id="security_audit_001",
        agent_type="security_auditor",
        primary_tasks=["vulnerability_scanning", "security_analysis"],
        produces_artifacts=[]
    )
```

## Key Features

### ✅ Complete Organizational Structure
- Executive → Director → Manager → Specialist hierarchy
- Clear authority and responsibility at each level

### ✅ Dynamic Agent Creation
- Managers create specialists tailored to specific challenges
- Factory pattern for consistent agent creation
- Custom specialists for unique requirements

### ✅ Web Search Intelligence
- Directors research current best practices before decisions
- Evidence-based recommendations with citations
- Continuous learning from industry standards

### ✅ Integrated with Existing System  
- Works with existing Executive Boardroom LLM routing
- Compatible with current agent architecture
- Maintains all existing functionality

### ✅ Systematic Problem-Solving
- **Engineering**: Debug → Test → Optimize → Deploy
- **Product**: Research → Analyze → Design → Test
- **Operations**: Monitor → Deploy → Secure → Scale

## Request Types & Routing

The system automatically routes requests to appropriate domains:

### Engineering Domain
- Keywords: "code", "implement", "debug", "fix", "test"
- Creates: Debugging, Testing, Optimization specialists
- Focus: Implementation excellence and code quality

### Product Domain  
- Keywords: "feature", "user", "ux", "ui", "requirements"
- Creates: User Research, UX Analysis specialists
- Focus: Feature strategy and user experience

### Operations Domain
- Keywords: "deploy", "infrastructure", "monitor", "security"
- Creates: Monitoring, Deployment, Security specialists  
- Focus: System reliability and operational excellence

## Architecture Benefits

1. **Scalable**: Easy to add new Directors, Managers, and Specialists
2. **Flexible**: Dynamic agent creation adapts to any challenge
3. **Intelligent**: Web search provides current best practices
4. **Comprehensive**: Covers technical, product, and operational domains
5. **Integrated**: Works seamlessly with existing LLM routing

The organizational hierarchy is now fully functional and ready for complex multi-domain requests!