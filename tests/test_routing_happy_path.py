from datetime import datetime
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


def _caps(model_type_value, *, code_ui: float, cost_score: float, latency_score: float) -> CapabilityVector:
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


def test_route_task_happy_path_scores_sorts_and_returns_decision():
    """Test ModelRouter.route_task() happy path - covers lines 288-296, 302-316"""
    
    # Choose up to 3 distinct ModelType values (fallback to duplicates if enum has fewer)
    types: List[ModelType] = list(ModelType)
    mt0 = types[0]
    mt1 = types[1] if len(types) > 1 else types[0] 
    mt2 = types[2] if len(types) > 2 else types[0]
    
    # Make three models that all satisfy constraints but have different scores.
    # Weights will be 1.0 for all components, so the best model should be mt1:
    # quality(code_ui)=0.9 + cost_score=0.3 + latency_score=0.3 = 1.5 (highest)
    m0 = ModelCapability(
        model_type=mt0,  # pass enum value so selected_model coerces cleanly
        display_name="Model 0",
        capabilities=_caps(mt0, code_ui=0.7, cost_score=0.1, latency_score=0.2),
        avg_response_time_ms=100.0,
        error_rate=0.01,
        availability=0.85,
        cost_per_1k_tokens=5.0,
        tokens_per_minute_limit=1000,
        best_task_types=[TaskType.CODE_UI],
    )
    
    m1 = ModelCapability(
        model_type=mt1,
        display_name="Model 1", 
        capabilities=_caps(mt1, code_ui=0.9, cost_score=0.3, latency_score=0.3),
        avg_response_time_ms=80.0,
        error_rate=0.005,
        availability=0.95,
        cost_per_1k_tokens=4.0,
        tokens_per_minute_limit=1200,
        best_task_types=[TaskType.CODE_UI],
    )
    
    m2 = ModelCapability(
        model_type=mt2,
        display_name="Model 2",
        capabilities=_caps(mt2, code_ui=0.4, cost_score=0.2, latency_score=0.1),
        avg_response_time_ms=120.0,
        error_rate=0.02,
        availability=0.90,
        cost_per_1k_tokens=3.5,
        tokens_per_minute_limit=800,
        best_task_types=[TaskType.CODE_UI],
    )
    
    router = ModelRouter(
        available_models=[m0, m1, m2],
        quality_weight=1.0,
        cost_weight=1.0,
        latency_weight=1.0,
    )
    
    # Neutral/low complexity to keep quality math simple
    complexity = TaskComplexity(
        technical_complexity=0.0,
        novelty=0.0,
        safety_risk=0.0,
        context_requirement=0.0,
        interdependence=0.0,
        estimated_tokens=100,
    )
    
    # Provide permissive constraints so all models pass the checks at 288–296.
    constraints = {"max_cost": 10.0, "min_availability": 0.5}
    
    decision = router.route_task(
        task_type=TaskType.CODE_UI,
        complexity=complexity,
        constraints=constraints,
    )
    
    # Assertions cover lines 302–316 (sorting, metadata, and return construction).
    assert decision.selected_model == m1.model_type  # best-scoring model chosen
    assert 0.0 <= decision.confidence <= 1.0
    assert decision.final_score >= decision.quality_score  # includes cost+latency components
    assert decision.task_type == TaskType.CODE_UI
    assert decision.complexity == complexity
    
    # Alternatives should include up to top 3; with 3 inputs, expect at least 1 alternative.
    assert isinstance(decision.alternatives, list) and len(decision.alternatives) >= 1
    
    # Optional timing metadata populated by lines 311–314.
    # Don't over-specify exact values; just ensure types are present.
    assert decision.estimated_completion_time is None or isinstance(decision.estimated_completion_time, (int, float))
    assert decision.suggested_timeout is None or isinstance(decision.suggested_timeout, (int, float))