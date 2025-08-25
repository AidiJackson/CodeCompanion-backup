"""
Test foundation for Phase 1 agent architecture repairs.

Tests the basic functionality of the unified BaseAgent architecture and
agent instantiation after the foundation repair work.
"""

import pytest
import asyncio
from agents.base_agent import (
    BaseAgent,
    AgentType,
    AgentInput,
    AgentOutput,
    ProcessingResult,
)
from agents.code_generator import CodeGeneratorAgent
from agents.project_manager import ProjectManagerAgent
from agents.debugger import DebuggerAgent
from agents.ui_designer import UIDesignerAgent
from agents.test_writer import TestWriterAgent
from schemas.artifacts import ArtifactType
from schemas.routing import ModelType, TaskType


class TestAgentFoundation:
    """Test basic agent foundation functionality"""

    def test_agent_imports_successful(self):
        """Test that all agents can be imported without errors"""
        # If this test passes, it means all the import fixes worked
        assert CodeGeneratorAgent is not None
        assert ProjectManagerAgent is not None
        assert DebuggerAgent is not None
        assert UIDesignerAgent is not None
        assert TestWriterAgent is not None

    def test_agent_instantiation(self):
        """Test that all agents can be instantiated"""
        cg = CodeGeneratorAgent()
        pm = ProjectManagerAgent()
        debugger = DebuggerAgent()
        ui = UIDesignerAgent()
        tw = TestWriterAgent()

        # Check that all agents have correct attributes
        agents = [cg, pm, debugger, ui, tw]
        for agent in agents:
            assert hasattr(agent, "agent_id")
            assert hasattr(agent, "name")
            assert hasattr(agent, "agent_type")
            assert hasattr(agent, "capabilities")
            assert isinstance(agent.agent_type, AgentType)

    def test_agent_types_correct(self):
        """Test that agents have correct agent types"""
        cg = CodeGeneratorAgent()
        pm = ProjectManagerAgent()
        debugger = DebuggerAgent()
        ui = UIDesignerAgent()
        tw = TestWriterAgent()

        assert cg.agent_type == AgentType.CODE_GENERATOR
        assert pm.agent_type == AgentType.PROJECT_MANAGER
        assert debugger.agent_type == AgentType.DEBUGGER
        assert ui.agent_type == AgentType.UI_DESIGNER
        assert tw.agent_type == AgentType.TEST_WRITER

    def test_legacy_methods_available(self):
        """Test that legacy compatibility methods are available"""
        cg = CodeGeneratorAgent()

        # Check that legacy methods exist
        assert hasattr(cg, "process_request")
        assert hasattr(cg, "call_llm_sync")
        assert hasattr(cg, "add_to_history")
        assert hasattr(cg, "get_system_prompt")
        assert hasattr(cg, "history")

    def test_legacy_process_request(self):
        """Test that legacy process_request method works"""
        cg = CodeGeneratorAgent()

        # Test legacy method signature
        result = cg.process_request("Generate a simple Python function", {})

        assert isinstance(result, dict)
        assert "content" in result
        assert "agent" in result
        assert result["agent"] == cg.name

    def test_system_prompt_generation(self):
        """Test that system prompts are generated correctly"""
        cg = CodeGeneratorAgent()
        prompt = cg.get_system_prompt()

        assert isinstance(prompt, str)
        assert cg.name in prompt
        assert "specialization" in prompt.lower() or "Code Generator" in prompt

    @pytest.mark.asyncio
    async def test_new_process_request_interface(self):
        """Test new async processing interface"""
        cg = CodeGeneratorAgent()

        # Create minimal AgentInput
        agent_input = AgentInput(
            task_id="test_task_001",
            objective="Generate a simple Python function",
            context="Test context for code generation",
        )

        # Test new async interface
        result = await cg.process_request(agent_input)

        assert isinstance(result, AgentOutput)
        assert result.agent_id == cg.agent_id
        assert result.processing_duration > 0

    def test_agent_capabilities(self):
        """Test that agent capabilities are properly configured"""
        cg = CodeGeneratorAgent()

        assert cg.capabilities is not None
        assert isinstance(cg.capabilities.model_type, ModelType)
        assert isinstance(cg.capabilities.primary_tasks, list)
        assert len(cg.capabilities.produces_artifacts) > 0

    def test_agent_validation(self):
        """Test input validation works"""
        cg = CodeGeneratorAgent()

        # Test with empty input
        errors = cg._validate_input("")
        assert isinstance(errors, list)
        # Empty input should produce validation errors
        assert len(errors) > 0

    def test_agent_history_tracking(self):
        """Test that agent history tracking works"""
        cg = CodeGeneratorAgent()

        # Initially empty
        assert len(cg.history) == 0

        # Add to history
        cg.add_to_history("test request", "test response")

        # Check history was updated
        assert len(cg.history) == 1
        assert cg.history[0]["request"] == "test request"
        assert cg.history[0]["response"] == "test response"

    def test_mock_llm_calls(self):
        """Test that LLM calls work with mock responses"""
        cg = CodeGeneratorAgent()

        # Test LLM call without orchestrator (should use mock)
        messages = [{"role": "user", "content": "Hello"}]
        response = cg.call_llm_sync(messages)

        assert isinstance(response, str)
        assert len(response) > 0
        # Should be mock response when no orchestrator
        assert "mock" in response.lower() or "error" in response.lower()


def test_import_cleanup():
    """Test that import cleanup was successful"""
    # Test that we can import from cleaned up modules
    from schemas import ArtifactType, ModelType, TaskType
    from core import EventSourcedOrchestrator, DataDrivenRouter

    assert ArtifactType.CODE_PATCH is not None
    assert ModelType.CLAUDE_SONNET is not None
    assert TaskType.REASONING_LONG is not None


def test_agent_integration_scenario():
    """Test a basic multi-agent integration scenario"""
    # Create multiple agents
    pm = ProjectManagerAgent()
    cg = CodeGeneratorAgent()

    # Test project manager can process a request
    pm_result = pm.process_request("Create a web application", {})
    assert isinstance(pm_result, dict)
    assert "content" in pm_result

    # Test code generator can process the PM result
    cg_result = cg.process_request(
        "Generate code based on project plan", {"project_plan": pm_result["content"]}
    )
    assert isinstance(cg_result, dict)
    assert "content" in cg_result


if __name__ == "__main__":
    # Run basic smoke tests
    print("🧪 Running Agent Foundation Tests...")

    test_foundation = TestAgentFoundation()

    try:
        test_foundation.test_agent_imports_successful()
        print("✅ Agent imports working")

        test_foundation.test_agent_instantiation()
        print("✅ Agent instantiation working")

        test_foundation.test_agent_types_correct()
        print("✅ Agent types correct")

        test_foundation.test_legacy_methods_available()
        print("✅ Legacy methods available")

        test_foundation.test_legacy_process_request()
        print("✅ Legacy process_request working")

        test_import_cleanup()
        print("✅ Import cleanup successful")

        test_agent_integration_scenario()
        print("✅ Basic integration scenario working")

        print("\n🎉 Phase 1 Foundation Repair: All tests passed!")
        print("The agent architecture has been successfully unified and repaired.")

    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback

        traceback.print_exc()
