#!/usr/bin/env python3
"""
Test script for the complete organizational hierarchy system.

This script demonstrates the full workflow:
Executive Boardroom -> Directors -> Managers -> Specialists -> LLM Execution
"""

import asyncio
import logging
from typing import Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_engineering_request():
    """Test an engineering-focused request through the full system"""
    
    print("="*60)
    print("TESTING: Engineering Request (Debug Issue)")
    print("="*60)
    
    try:
        from core.boardroom import get_executive_boardroom
        
        boardroom = get_executive_boardroom()
        
        request = "Fix the authentication bug that's causing login failures"
        context = {
            'session_id': 'test_session',
            'request_id': 'test_req_001',
            'workspace': '.',
            'user_preferences': {},
            'environment_capabilities': {'capabilities': {'write_files': True}}
        }
        
        # 1. Executive decision
        print("\n1. EXECUTIVE BOARDROOM ANALYSIS:")
        decision = await boardroom.analyze_request_collaboratively(request, context)
        
        print(f"Lead LLM: {decision.lead_llm.value}")
        print(f"Confidence: {decision.confidence}")
        print(f"Reasoning: {decision.reasoning}")
        print(f"Collaborative Insights: {decision.collaborative_insights}")
        
        # 2. Full coordination (Hierarchy + LLM)
        print("\n2. FULL SYSTEM COORDINATION:")
        response = await boardroom.coordinate_response(request, decision, context)
        print(response)
        
    except Exception as e:
        print(f"Engineering test failed: {e}")
        import traceback
        traceback.print_exc()

async def test_product_request():
    """Test a product-focused request through the full system"""
    
    print("\n" + "="*60)
    print("TESTING: Product Request (User Research)")
    print("="*60)
    
    try:
        from core.boardroom import get_executive_boardroom
        
        boardroom = get_executive_boardroom()
        
        request = "Research user behavior for the new dashboard feature"
        context = {
            'session_id': 'test_session',
            'request_id': 'test_req_002',
            'workspace': '.',
            'user_preferences': {},
            'environment_capabilities': {'capabilities': {'write_files': True}}
        }
        
        # 1. Executive decision
        print("\n1. EXECUTIVE BOARDROOM ANALYSIS:")
        decision = await boardroom.analyze_request_collaboratively(request, context)
        
        print(f"Lead LLM: {decision.lead_llm.value}")
        print(f"Confidence: {decision.confidence}")
        print(f"Reasoning: {decision.reasoning}")
        
        # 2. Full coordination
        print("\n2. FULL SYSTEM COORDINATION:")
        response = await boardroom.coordinate_response(request, decision, context)
        print(response)
        
    except Exception as e:
        print(f"Product test failed: {e}")
        import traceback
        traceback.print_exc()

async def test_operations_request():
    """Test an operations-focused request through the full system"""
    
    print("\n" + "="*60)
    print("TESTING: Operations Request (Monitoring Setup)")
    print("="*60)
    
    try:
        from core.boardroom import get_executive_boardroom
        
        boardroom = get_executive_boardroom()
        
        request = "Set up monitoring and alerting for the production deployment"
        context = {
            'session_id': 'test_session',
            'request_id': 'test_req_003',
            'workspace': '.',
            'user_preferences': {},
            'environment_capabilities': {'capabilities': {'write_files': True}}
        }
        
        # 1. Executive decision
        print("\n1. EXECUTIVE BOARDROOM ANALYSIS:")
        decision = await boardroom.analyze_request_collaboratively(request, context)
        
        print(f"Lead LLM: {decision.lead_llm.value}")
        print(f"Confidence: {decision.confidence}")
        print(f"Reasoning: {decision.reasoning}")
        
        # 2. Full coordination
        print("\n2. FULL SYSTEM COORDINATION:")
        response = await boardroom.coordinate_response(request, decision, context)
        print(response)
        
    except Exception as e:
        print(f"Operations test failed: {e}")
        import traceback
        traceback.print_exc()

async def test_specialist_factory():
    """Test the specialist agent factory directly"""
    
    print("\n" + "="*60)
    print("TESTING: Specialist Agent Factory")
    print("="*60)
    
    try:
        from agents.specialist_factory import get_specialist_factory, SpecialistType
        from schemas.artifacts import AgentInput
        from agents.base_agent import AgentContext
        
        factory = get_specialist_factory()
        
        print("\n1. Available Specialists:")
        specialists = factory.get_available_specialists()
        for specialist in specialists:
            print(f"  - {specialist}")
        
        print("\n2. Creating Debugging Specialist:")
        debug_agent = factory.create_specialist(
            SpecialistType.DEBUGGING, 
            "test_debug_001"
        )
        
        print(f"Created: {debug_agent.agent_id}")
        print(f"Capabilities: {debug_agent.capabilities.primary_tasks}")
        
        # Test specialist execution
        print("\n3. Testing Specialist Execution:")
        context = AgentContext(
            session_id='test',
            request_id='req_test',
            user_preferences={},
            environment_capabilities={},
            previous_outputs=[],
            current_workspace='.'
        )
        
        agent_input = AgentInput(
            task_description="Debug the null pointer exception in user service",
            correlation_id="test_correlation"
        )
        
        result = await debug_agent.execute_with_context(agent_input, context)
        print(f"Success: {result.success}")
        print(f"Result: {result.content[:200]}...")
        
    except Exception as e:
        print(f"Specialist factory test failed: {e}")
        import traceback
        traceback.print_exc()

async def test_hierarchy_directly():
    """Test the organizational hierarchy directly"""
    
    print("\n" + "="*60)
    print("TESTING: Organizational Hierarchy Direct")
    print("="*60)
    
    try:
        from core.hierarchy import get_organizational_hierarchy
        
        hierarchy = get_organizational_hierarchy()
        
        test_requests = [
            "Debug authentication issue",
            "Research user preferences for new feature",
            "Set up CI/CD pipeline monitoring"
        ]
        
        for i, request in enumerate(test_requests, 1):
            print(f"\n{i}. Request: {request}")
            
            context = {'test': True}
            response = await hierarchy.route_request(request, context)
            
            print(f"   Domain: {response['domain']}")
            print(f"   Director: {response['director_guidance']['strategic_approach']}")
            print(f"   Manager: {response['manager_execution']['execution_approach']}")
            print(f"   Specialist: {response['manager_execution']['specialist_created']}")
            
    except Exception as e:
        print(f"Hierarchy direct test failed: {e}")
        import traceback
        traceback.print_exc()

async def main():
    """Run all tests"""
    
    print("ORGANIZATIONAL HIERARCHY SYSTEM TEST")
    print("="*60)
    
    # Test components individually first
    await test_specialist_factory()
    await test_hierarchy_directly()
    
    # Test full system integration
    await test_engineering_request()
    await test_product_request() 
    await test_operations_request()
    
    print("\n" + "="*60)
    print("ALL TESTS COMPLETED")
    print("="*60)

if __name__ == "__main__":
    asyncio.run(main())