from typing import Dict, Any
import json
import time
from .base_agent import BaseAgent, AgentType


class ProjectManagerAgent(BaseAgent):
    """Project Manager Agent - Central orchestrator for planning, coordination, and LLM debate."""

    def __init__(self):
        super().__init__(
            name="Project Manager",
            role="Project Orchestrator",
            specialization="Planning, coordination, decision-making across multi-LLM agents",
            agent_type=AgentType.PROJECT_MANAGER,
        )
        self.project_templates = {
            "Web Application": {
                "structure": ["frontend/", "backend/", "database/", "tests/"],
                "technologies": ["React/Vue", "Node.js/Python", "PostgreSQL/MongoDB"],
                "phases": [
                    "Requirements",
                    "Design",
                    "Development",
                    "Testing",
                    "Deployment",
                ],
            },
            "API Service": {
                "structure": ["src/", "tests/", "docs/", "config/"],
                "technologies": ["FastAPI/Express", "Database", "Authentication"],
                "phases": ["API Design", "Implementation", "Testing", "Documentation"],
            },
            "Data Pipeline": {
                "structure": ["data/", "processing/", "models/", "output/"],
                "technologies": ["Python", "Apache Airflow", "Data Storage"],
                "phases": [
                    "Data Analysis",
                    "Pipeline Design",
                    "Implementation",
                    "Monitoring",
                ],
            },
        }

    def process_request(
        self, request: str, context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Process project management requests and run a multi-LLM debate when needed."""
        context = context or {}

        # Collect opinions from all 3 "big brain" LLMs
        opinions = {}
        for model, label in [
            ("claude-sonnet", "Claude Analyzer"),
            ("gpt-4", "GPT-4 Fixer"),
            ("gemini-pro", "Gemini EnvDoctor"),
        ]:
            messages = [
                {
                    "role": "system",
                    "content": f"You are {label}. Respond to this project query.",
                },
                {"role": "user", "content": request},
            ]
            try:
                opinions[label] = self.call_specific_llm(model, messages)
            except Exception as e:
                opinions[label] = f"⚠️ Error calling {label}: {e}"

        # Ask PM (this agent) to synthesize and decide
        summary_prompt = {
            "role": "system",
            "content": self.get_system_prompt()
            + """

Compare the following agent opinions, identify consensus vs dissent, and make a final decision.
Output format:
- Agent Opinions
- Consensus
- Dissent
- Final Decision
- Reasoning
- Next Action
""",
        }
        user_prompt = {"role": "user", "content": json.dumps(opinions, indent=2)}

        decision = self.call_llm_sync([summary_prompt, user_prompt])

        # Store history
        self.add_to_history(request, decision)

        return {
            "content": decision,
            "agent": self.name,
            "handoff_to": None,
            "opinions": opinions,
        }

    def process_handoff(
        self, handoff_content: str, context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Process handoff from another agent (simpler flow)."""
        context = context or {}
        messages = [
            {"role": "system", "content": self.get_system_prompt()},
            {
                "role": "user",
                "content": f"Handoff from another agent: {handoff_content}\n\nProject context: {json.dumps(context, indent=2)}",
            },
        ]

        response_content = self.call_llm_sync(messages, temperature=0.5)
        self.add_to_history(f"Handoff: {handoff_content}", response_content)

        return {
            "content": f"**Project Manager Update:**\n\n{response_content}",
            "agent": self.name,
        }

    def call_specific_llm(self, model: str, messages: list) -> str:
        """Call a specific LLM (Claude, GPT-4, Gemini) via orchestrator."""
        return self.orchestrator.call_model_sync(model, messages)

    def generate_project_structure(self, request: str) -> str:
        """Generate a suggested project structure."""
        if "web" in request.lower() or "app" in request.lower():
            template = self.project_templates["Web Application"]
        elif "api" in request.lower():
            template = self.project_templates["API Service"]
        elif "data" in request.lower():
            template = self.project_templates["Data Pipeline"]
        else:
            template = self.project_templates["Web Application"]

        structure = "```\n"
        for folder in template["structure"]:
            structure += f"📁 {folder}\n"
        structure += "```\n"

        structure += f"\n**Technologies:** {', '.join(template['technologies'])}\n"
        structure += f"**Development Phases:** {' → '.join(template['phases'])}"

        return structure

    def generate_project_files(self, request: str) -> Dict[str, str]:
        """Generate initial project files (README + config)."""
        files = {}

        files["README.md"] = f"""# Project Overview

## Description
{request}

## Project Structure
- Frontend: User interface and user experience
- Backend: Server-side logic and APIs
- Database: Data storage and management
- Tests: Quality assurance and validation

## Development Phases
1. **Requirements Analysis**
2. **System Design**
3. **Implementation**
4. **Testing**
5. **Deployment**

## Getting Started
1. Review requirements and design documents
2. Set up development environment
3. Begin implementation following the project structure
4. Run tests to ensure quality
5. Deploy to production
"""

        files["project.json"] = json.dumps(
            {
                "name": "Generated Project",
                "version": "1.0.0",
                "description": request,
                "created_by": "CodeCompanion Multi-Agent System",
                "agents_involved": ["project_manager"],
                "status": "initialized",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            },
            indent=2,
        )

        return files

    def get_system_prompt(self) -> str:
        """System prompt for PM agent."""
        base_prompt = super().get_system_prompt()
        return (
            base_prompt
            + """
As the Project Manager agent, you:
- Analyze project requirements and create structured plans
- Gather opinions from specialist agents (Claude, GPT-4, Gemini)
- Compare their suggestions, highlight consensus vs dissent
- Make a final decision with reasoning
- Keep a log of dissent for accountability
- Provide clear next actions

Always return output in the requested format:
- Agent Opinions
- Consensus
- Dissent
- Final Decision
- Reasoning
- Next Action
"""
        )

    def _validate_input(self, agent_input) -> list:
        """Validate input for project manager specific requirements"""
        errors = []

        # Project manager can handle most input types, minimal validation
        if not agent_input:
            errors.append("Input cannot be empty")

        return errors

    async def _process_request(self, agent_input):
        """Simple stub implementation for backwards compatibility"""
        from agents.base_agent import ProcessingResult

        # Convert old-style process_request to new interface
        try:
            result = self.process_request(str(agent_input), {})
            return ProcessingResult(
                success=True, output=result, artifacts=[], metadata={}
            )
        except Exception as e:
            return ProcessingResult(
                success=False, output=str(e), artifacts=[], metadata={}
            )
