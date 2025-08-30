# CodeCompanion Architecture Graph

## High-Level System Overview

```mermaid
graph TB
    subgraph "Entry Points"
        CLI[CLI Client<br/>cli.py]
        WEB[Web UI<br/>app.py<br/>Streamlit]
        API[API Server<br/>server.py<br/>FastAPI:5050]
        CCLI[CodeCompanion CLI<br/>codecompanion/cli.py]
    end

    subgraph "API Layer"
        FASTAPI[FastAPI Application<br/>api.py]
        AUTH[Token Auth<br/>require_token()]
        ENDPOINTS["/health, /keys, /run_real"]
    end

    subgraph "Core Orchestration"
        ORCH[Event-Sourced Orchestrator<br/>core/orchestrator.py]
        LIVE[Live Orchestrator<br/>core/live_orchestrator.py]
        PARALLEL[Parallel Execution<br/>core/parallel_execution.py]
        ROUTER[Intelligent Router<br/>core/intelligent_router.py]
    end

    subgraph "Event System"
        BUS[Event Bus<br/>bus.py<br/>Redis Streams]
        STREAM[Event Streaming<br/>core/event_streaming.py]
    end

    subgraph "AI Agents"
        BASE[Base Agent<br/>agents/base_agent.py]
        CLAUDE[Claude Agent<br/>agents/claude_agent.py]
        GPT4[GPT-4 Agent<br/>agents/gpt4_agent.py]
        GEMINI[Gemini Agent<br/>agents/gemini_agent.py]
        LIVE_AGENTS[Live Agent Workers<br/>agents/live_agent_workers.py]
    end

    subgraph "AI Models (External APIs)"
        ANTHROPIC[Anthropic Claude API]
        OPENAI[OpenAI GPT-4 API]
        GOOGLE[Google Gemini API]
    end

    subgraph "Schema & Artifacts"
        SCHEMAS[Schema Definitions<br/>schemas/]
        ARTIFACTS[Artifact Handler<br/>core/artifacts.py]
        VALIDATOR[Artifact Validator]
    end

    subgraph "Storage & Persistence"
        DB[Database Manager<br/>storage/database_manager.py]
        MEMORY[Vector Store<br/>memory/vector_store.py]
        PERF[Performance Store<br/>storage/performance_store.py]
    end

    subgraph "Configuration & Settings"
        CONFIG[Settings<br/>settings.py]
        STARTUP[Startup Logs<br/>startup_logs.py]
    end

    subgraph "Monitoring & Quality"
        MONITOR[Performance Tracker<br/>monitoring/performance_tracker.py]
        QUALITY[Quality Dashboard<br/>monitoring/quality_dashboard.py]
        COST[Cost Governor<br/>core/cost_governor.py]
    end

    %% Entry Point Connections
    CLI --> API
    WEB --> FASTAPI
    API --> FASTAPI
    CCLI --> ANTHROPIC

    %% API Layer
    FASTAPI --> AUTH
    FASTAPI --> ENDPOINTS
    FASTAPI --> ORCH

    %% Core Orchestration Flow
    ORCH --> BUS
    LIVE --> ORCH
    PARALLEL --> ORCH
    ROUTER --> LIVE_AGENTS

    %% Event System
    BUS --> STREAM
    STREAM --> ORCH

    %% Agent Architecture
    BASE --> CLAUDE
    BASE --> GPT4
    BASE --> GEMINI
    LIVE_AGENTS --> CLAUDE
    LIVE_AGENTS --> GPT4
    LIVE_AGENTS --> GEMINI

    %% External API Connections
    CLAUDE --> ANTHROPIC
    GPT4 --> OPENAI
    GEMINI --> GOOGLE

    %% Data Flow
    ORCH --> ARTIFACTS
    ARTIFACTS --> SCHEMAS
    ARTIFACTS --> VALIDATOR
    ORCH --> DB
    ORCH --> MEMORY

    %% Configuration
    CONFIG --> ORCH
    CONFIG --> FASTAPI
    STARTUP --> CONFIG

    %% Monitoring
    ORCH --> MONITOR
    MONITOR --> QUALITY
    COST --> MONITOR

    style CLI fill:#e1f5fe
    style WEB fill:#e1f5fe
    style API fill:#e1f5fe
    style CCLI fill:#e1f5fe
    style ORCH fill:#f3e5f5
    style BUS fill:#fff3e0
    style CLAUDE fill:#e8f5e8
    style GPT4 fill:#e8f5e8
    style GEMINI fill:#e8f5e8
```

## Data Flow Architecture

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant API
    participant Orchestrator
    participant Router
    participant Agents
    participant AI_APIs
    participant Database

    User->>CLI: codecompanion "Build an app"
    CLI->>API: POST /run_real {"objective": "..."}
    API->>Orchestrator: start_workflow()
    Orchestrator->>Router: route_task(complexity, type)
    Router->>Agents: assign_agents([claude, gpt4])
    
    loop Parallel Execution
        Agents->>AI_APIs: API calls (Claude/GPT-4/Gemini)
        AI_APIs->>Agents: AI responses
        Agents->>Orchestrator: publish_artifact()
        Orchestrator->>Database: store_progress()
    end
    
    Orchestrator->>API: workflow_complete(artifacts)
    API->>CLI: JSON response with artifacts
    CLI->>User: Display results + save to files
```

## Component Dependencies

```mermaid
graph TD
    subgraph "Layer 1: Entry Points"
        L1A[CLI Clients]
        L1B[Web UI]
        L1C[API Server]
    end

    subgraph "Layer 2: API & Routing"
        L2A[FastAPI Application]
        L2B[Authentication]
        L2C[Request Routing]
    end

    subgraph "Layer 3: Core Logic"
        L3A[Orchestration Engine]
        L3B[Agent Management]
        L3C[Event Streaming]
    end

    subgraph "Layer 4: AI Integration"
        L4A[AI Agent Wrappers]
        L4B[Model Routing]
        L4C[Quality Control]
    end

    subgraph "Layer 5: External Services"
        L5A[AI APIs]
        L5B[Redis]
        L5C[Database]
    end

    L1A --> L2A
    L1B --> L2A
    L1C --> L2A
    
    L2A --> L3A
    L2B --> L3A
    L2C --> L3A
    
    L3A --> L4A
    L3B --> L4A
    L3C --> L4A
    
    L4A --> L5A
    L4B --> L5A
    L4C --> L5B
    
    L3A --> L5C
    L3C --> L5B
```

## Key System Components

### 1. Entry Points & Interfaces

- **Web UI (app.py)**: Streamlit-based interface with embedded API server
- **CLI Client (cli.py)**: Command-line interface for API interaction
- **API Server (server.py)**: Production FastAPI server on port 5050
- **CodeCompanion CLI**: Standalone tool for direct AI interactions

### 2. Core Orchestration Engine

- **Event-Sourced Orchestrator**: Manages workflow state through immutable events
- **Live Orchestrator**: Coordinates real AI agents with quality cascading
- **Parallel Execution Engine**: Handles concurrent agent operations
- **Intelligent Router**: Routes tasks based on complexity and agent capabilities

### 3. AI Agent Architecture

- **Base Agent**: Abstract interface defining agent contracts
- **Specialized Agents**: Claude, GPT-4, and Gemini implementations
- **Live Agent Workers**: Production agent coordination
- **Agent Capabilities**: Structured capability declarations and routing

### 4. Event & Communication System

- **Redis Event Bus**: Production event streaming with Redis Streams
- **Event Streaming**: Real-time event orchestration and monitoring
- **Schema-Driven Communication**: Structured artifact exchange

### 5. Storage & Persistence

- **Database Manager**: SQLite-based project and performance storage
- **Vector Memory Store**: Vector-based memory and similarity search
- **Performance Store**: Metrics and learning data persistence

### 6. Quality & Monitoring

- **Quality Cascade**: Multi-agent review and validation
- **Performance Tracking**: Real-time performance metrics
- **Cost Governor**: Usage and cost monitoring
- **Consensus Validator**: Multi-agent agreement validation

## Architectural Patterns

### Event Sourcing
- All workflow state changes captured as immutable events
- Full audit trail and replay capability
- Event-driven agent coordination

### Multi-Agent Orchestration
- Specialized agents for different task types
- Intelligent task routing and load balancing
- Quality cascading through agent chains

### Schema-Driven Communication
- Structured artifact definitions (SpecDoc, CodePatch, etc.)
- Type-safe agent input/output contracts
- Validation and quality assurance

### Microservices Architecture
- Separation of concerns (API, UI, Orchestration)
- Independent scaling and deployment
- Service discovery and health monitoring

## Data Flow Patterns

### 1. Request Processing
```
User Input → CLI/Web → API → Orchestrator → Agent Assignment → Parallel Execution → Result Aggregation → Response
```

### 2. Event Streaming
```
Agent Action → Event Publication → Redis Streams → Event Handlers → State Updates → UI Updates
```

### 3. Quality Cascade
```
Primary Agent → Secondary Agent Review → Tertiary Agent Validation → Consensus → Final Artifact
```

### 4. Learning Loop
```
Task Execution → Performance Metrics → Learning Engine → Router Updates → Improved Routing
```

## Configuration & Deployment

### Environment Configuration
- **Development**: Mock event bus, local SQLite, demo mode
- **Production**: Redis Streams, token authentication, performance monitoring
- **API Keys**: Anthropic, OpenAI, Google Gemini integration

### Deployment Options
1. **Standalone**: CodeCompanion CLI with direct API access
2. **Local Development**: Streamlit + embedded API server
3. **Production**: Separate API server (port 5050) + web interface

### Monitoring & Observability
- Real-time performance tracking
- Quality metrics and dashboards
- Cost governance and usage monitoring
- Event stream monitoring and debugging

## Critical Issues Analysis (Updated 2025-08-29)

### 1. Type System Crisis (375 Errors)
```mermaid
graph TD
    A[BaseAgent Architecture] --> B[Old Pattern: name, role, specialization]
    A --> C[New Pattern: agent_id, capabilities, contracts]
    B --> D[code_generator.py - 22 errors]
    B --> E[debugger.py - uncovered]
    B --> F[ui_designer.py - uncovered]
    C --> G[claude_agent.py - partial migration]
    C --> H[New agents - proper structure]
    
    style A fill:#ff6b6b
    style B fill:#feca57
    style C fill:#48ca48
    style D fill:#ff6b6b
    style E fill:#ff6b6b
    style F fill:#ff6b6b
```

**Impact**: 375 type errors preventing safe deployment and CI/CD integration

### 2. Test Coverage Catastrophe (11%)
```mermaid
pie title Test Coverage Distribution
    "Missed Code" : 89
    "Covered Code" : 11
```

**Critical Gaps**:
- Main application (app.py): 0% coverage (1,925 statements)
- Agent implementations: 0-59% coverage 
- API endpoints: 40% coverage
- Core orchestration: 37% coverage

### 3. Code Quality Debt (96 Lint Errors)
```mermaid
graph LR
    A[Linting Issues] --> B[Import Problems - 77%]
    A --> C[Code Style - 15%]
    A --> D[Undefined Names - 8%]
    
    B --> E[Star Imports - F405/F403]
    B --> F[Import Ordering - E402]
    C --> G[Bare Excepts - E722]
    D --> H[Missing Definitions - F821]
```

## Architectural Inconsistency Map

### Agent Layer Problems
```mermaid
graph TD
    subgraph "Agent Architecture Crisis"
        OLD[Old BaseAgent Pattern]
        NEW[New BaseAgent Pattern]
        
        OLD --> CG[code_generator.py<br/>❌ 22 type errors]
        OLD --> PM[project_manager_agent.py<br/>❌ 58 uncovered statements]
        OLD --> DBG[debugger.py<br/>❓ Unknown status]
        OLD --> UI[ui_designer.py<br/>❓ Unknown status]
        
        NEW --> CA[claude_agent.py<br/>⚠️ Partial implementation]
        NEW --> BA[base_agent.py<br/>✅ Complete structure]
    end
    
    style OLD fill:#ff6b6b
    style NEW fill:#48ca48
    style CG fill:#ff6b6b
    style PM fill:#ff6b6b
    style DBG fill:#feca57
    style UI fill:#feca57
    style CA fill:#feca57
    style BA fill:#48ca48
```

### Integration Failure Points
```mermaid
graph TD
    A[Type Errors] --> B[CI/CD Blocked]
    C[Low Test Coverage] --> D[Deployment Risk]
    E[Import Issues] --> F[Runtime Failures]
    G[Asyncio Stubs] --> H[Performance Issues]
    
    B --> I[No Automated Quality Gates]
    D --> I
    F --> I
    H --> I
    
    I --> J[Production Deployment Impossible]
    
    style A fill:#ff6b6b
    style C fill:#ff6b6b
    style E fill:#feca57
    style G fill:#feca57
    style J fill:#ff0000,color:#fff
```

## Recommended Recovery Plan

### Phase 1: Foundation Repair (Week 1-2)
**CRITICAL**: Unblock development pipeline
1. **Agent Architecture Unification**
   - Migrate all agents to new BaseAgent pattern
   - Fix 375 type errors
   - Ensure proper async/await patterns

2. **Import Structure Cleanup**  
   - Replace star imports with explicit imports
   - Fix undefined symbol errors
   - Resolve circular dependencies

3. **Basic Test Coverage**
   - Create skeleton tests for all agents
   - Add integration tests for core workflows
   - Target: 40% coverage minimum

### Phase 2: Quality Foundation (Week 3-4)  
**HIGH**: Enable safe development
1. **Comprehensive Testing**
   - Agent unit tests with mocking
   - API endpoint integration tests
   - Error condition testing
   - Target: 80% coverage

2. **Code Quality Standards**
   - Fix all linting errors
   - Add pre-commit hooks
   - Implement type checking in CI

3. **Technical Debt Cleanup**
   - Remove backup files and test artifacts
   - Consolidate database files
   - Clean up asyncio.sleep() stubs

### Phase 3: Production Hardening (Week 5-6)
**MEDIUM**: Enable production deployment
1. **Performance & Monitoring**
   - Add comprehensive logging
   - Implement performance monitoring
   - Create health check endpoints

2. **Security & Reliability**
   - Add request rate limiting
   - Implement proper error handling
   - Add API key rotation
   - Circuit breakers for external APIs

## Success Metrics
- **Type Errors**: 375 → < 10 (97% reduction)
- **Test Coverage**: 11% → 80%+ (7x improvement)
- **Linting Score**: 96 errors → 0 (100% clean)
- **CI/CD**: Enable automated quality gates
- **Deployment**: Production-ready state

## Implementation Priority Matrix

```mermaid
graph TD
    subgraph "CRITICAL (Do First)"
        C1[Agent Architecture Fix]
        C2[Basic Test Framework]
        C3[Import Cleanup]
    end
    
    subgraph "HIGH (Next)"
        H1[Comprehensive Testing]
        H2[Linting Resolution]
        H3[Dead Code Removal]
    end
    
    subgraph "MEDIUM (Then)"
        M1[Asyncio Stub Replacement]
        M2[Database Consolidation]
        M3[Error Handling]
    end
    
    subgraph "LOW (Finally)"
        L1[Performance Optimization]
        L2[Security Hardening]
        L3[Monitoring Enhancement]
    end
    
    C1 --> H1
    C2 --> H1
    C3 --> H2
    H1 --> M1
    H2 --> M2
    H3 --> M3
    M1 --> L1
    M2 --> L2
    M3 --> L3
```

**Estimated Timeline**: 4-6 weeks for production-ready state with dedicated development effort.