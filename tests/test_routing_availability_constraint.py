from typing import List

import pytest

from schemas.routing import (  # type: ignore
    CapabilityVector,
    TaskComplexity,
    ModelCapability,
    ModelRouter,
    TaskType,
    ModelType,
)


def _caps(model_type_value, *, code_ui: float = 0.7, cost_score: float = 0.1, latency_score: float = 0.1) -> CapabilityVector:
    """Helper to create CapabilityVector with all required fields."""
    return CapabilityVector(
        model_type=model_type_value,
        reasoning_long=0.1,
        code_ui=code_ui,
        code_backend=0.1,
        test_gen=0.1,
        code_review=0.1,
        documentation=0.1,
        debugging=0.1,
        architecture=0.1,
        latency_score=latency_score,
        cost_score=cost_score,
        context_length=8192,
        version="v1",
        provider="test",
        last_updated="2024-01-01",
    )


def test_route_task_min_availability_constraint_filters_model():
    """Test that min_availability constraint filters out low-availability models - covers line 292"""
    
    types: List[ModelType] = list(ModelType)
    mt0 = types[0]
    mt1 = types[1] if len(types) > 1 else types[0]
    
    # Create two models: one with low availability, one with high availability
    low_availability_model = ModelCapability(
        model_type=mt0,
        display_name="Low Availability Model",
        capabilities=_caps(mt0, code_ui=0.9, cost_score=0.3, latency_score=0.3),
        avg_response_time_ms=100.0,
        error_rate=0.01,
        availability=0.5,  # Low availability - should be filtered out
        cost_per_1k_tokens=2.0,  # Within cost constraint
        tokens_per_minute_limit=1000,
        best_task_types=[TaskType.CODE_UI],
    )
    
    high_availability_model = ModelCapability(
        model_type=mt1,
        display_name="High Availability Model", 
        capabilities=_caps(mt1, code_ui=0.8, cost_score=0.2, latency_score=0.2),
        avg_response_time_ms=120.0,
        error_rate=0.02,
        availability=0.95,  # High availability - should pass
        cost_per_1k_tokens=3.0,  # Within cost constraint
        tokens_per_minute_limit=800,
        best_task_types=[TaskType.CODE_UI],
    )
    
    router = ModelRouter(
        available_models=[low_availability_model, high_availability_model],
        quality_weight=1.0,
        cost_weight=1.0,
        latency_weight=1.0,
    )
    
    complexity = TaskComplexity(
        technical_complexity=0.0,
        novelty=0.0,
        safety_risk=0.0,
        context_requirement=0.0,
        interdependence=0.0,
        estimated_tokens=100,
    )
    
    # Set min_availability constraint that will filter out the first model
    # This should trigger the continue statement at line 292
    constraints = {
        "max_cost": 10.0,  # Both models pass this
        "min_availability": 0.8  # Only high_availability_model passes this
    }
    
    decision = router.route_task(
        task_type=TaskType.CODE_UI,
        complexity=complexity,
        constraints=constraints,
    )
    
    # The low availability model should be filtered out, high availability model selected
    assert decision.selected_model == high_availability_model.model_type
    assert decision.availability_score == high_availability_model.availability