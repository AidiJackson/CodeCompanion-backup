# CodeCompanion Reference Guide

## What This Is
**CodeCompanion** is a sophisticated **Universal AI Agent System** that coordinates specialized AI agents (Claude, GPT-4, Gemini) to handle complex software development tasks through event-sourced workflows.

## Key Capabilities
- **Multi-Agent Orchestration**: Coordinates specialized AI agents for different tasks
- **Event-Driven Architecture**: Uses Redis Streams for real-time agent coordination
- **Intelligent Task Routing**: ML-powered routing based on task complexity and agent capabilities
- **Quality Cascade Validation**: Multi-layer quality checks with consensus validation
- **Real-time Monitoring**: Performance tracking and cost governance
- **Flexible Deployment**: CLI tool, web UI, and production API server

## Architecture Overview
```
├── Entry Points (CLI, Web UI, REST API)
├── API & Authentication (FastAPI with token protection)
├── Core Orchestration (Event-sourced orchestrator, Live orchestrator)
├── Agent Management (Base agents, Specialized AI agents)
├── AI Integration (Claude, GPT-4, Gemini APIs)
├── Storage & Persistence (Database, Vector store, Performance tracking)
└── External Services (AI APIs, Redis, Database)
```

## Entry Points
1. **Primary CLI** (`codecompanion/cli.py`) - Main CodeCompanion CLI with agent workflow automation
2. **REST API Server** (`api.py`) - Token-protected FastAPI server for agent orchestration  
3. **Streamlit Web UI** (`app.py`) - Interactive dashboard with real-time monitoring
4. **Direct CLI Client** (`cli.py`) - Typer-based CLI for API interaction
5. **Production Server** (`server.py`) - Standalone FastAPI server on port 5050

## Technology Stack
- **Python 3.9+** (Primary language)
- **FastAPI** - REST API server with token authentication
- **Streamlit** - Interactive web dashboard
- **Pydantic** - Data validation and schema definitions  
- **Typer** - CLI interface construction
- **httpx** - Async HTTP client for AI API calls

## AI Integrations
- **Anthropic Claude** (claude-3-5-sonnet-20241022) - Primary reasoning
- **OpenAI GPT-4** (gpt-4o, gpt-4o-mini) - Code generation
- **Google Gemini** (gemini-1.5-flash) - Optimization tasks
- **OpenRouter** - Unified API access to multiple models

## Key Directories
- `/agents/` - Agent implementations (Base, Claude, GPT-4, Gemini, specialized agents)
- `/core/` - Orchestration engine, routers, execution engines, quality systems
- `/schemas/` - Pydantic data models and validation schemas  
- `/services/` - Real AI API integrations and HTTP utilities
- `/storage/` - Database management, performance storage, memory systems
- `/monitoring/` - Performance tracking and quality dashboards
- `/utils/` - Common utilities and helpers
- `/tests/` - Test suite (currently 11% coverage)

## Current Critical Issues
### Code Quality Crisis
- **375 Type Errors** - Agent architecture inconsistencies blocking production
- **11% Test Coverage** - Critical gap in quality assurance
- **96 Linting Errors** - Import issues and code style problems

### Technical Debt
- Multiple backup files (.bak) that can be removed
- Test directories (test-fresh/, test-install/) ready for cleanup  
- Patch files (patch_*.diff) that can be archived
- Multiple database files in different locations need consolidation

### Asyncio.sleep() Stubs
- **23 asyncio.sleep() calls** identified across codebase
- **5 calls in core components** that need replacement with real implementations
- Located in: `core/parallel_execution.py`, `core/live_orchestrator.py`, `core/event_streaming.py`

## Configuration Files
- `pyproject.toml` - Package configuration and dependencies
- `requirements.txt` - Production dependencies
- `settings.py` - Environment-based configuration management

## Quick Start Commands
```bash
# Install dependencies
pip install -e .

# Run CLI
python -m codecompanion --help

# Start API server
python api.py

# Launch web UI
streamlit run app.py

# Run tests
pytest
```

## Development Priority
1. **Critical**: Fix 375 type errors, increase test coverage
2. **High**: Address linting errors, remove technical debt
3. **Medium**: Replace asyncio.sleep() stubs, implement error handling

This is an advanced multi-agent system with sophisticated architecture but needs focused effort on code quality and testing for production readiness.