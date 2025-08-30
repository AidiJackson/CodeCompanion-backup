from typing import Any, cast
import pytest

from schemas.routing import (  # type: ignore
    CapabilityVector,
    TaskComplexity,
    ModelCapability,
    ModelRouter,
    TaskType,
    ModelType,
)


def _capabilities(
    *,
    code_ui: float = 0.7,
    code_backend: float = 0.6,
    reasoning_long: float = 0.5,
    test_gen: float = 0.4,
    code_review: float = 0.3,
    documentation: float = 0.2,
    debugging: float = 0.1,
    architecture: float = 0.8,
    latency_score: float = 0.1,
    cost_score: float = 0.1,
) -> CapabilityVector:
    """Helper to instantiate CapabilityVector with all required fields."""
    return CapabilityVector(
        model_type=ModelType.CLAUDE_HAIKU,
        reasoning_long=reasoning_long,
        code_ui=code_ui,
        code_backend=code_backend,
        test_gen=test_gen,
        code_review=code_review,
        documentation=documentation,
        debugging=debugging,
        architecture=architecture,
        latency_score=latency_score,
        cost_score=cost_score,
        context_length=8192,
        version="v1",
        provider="test",
        last_updated="2024-01-01",
    )


def test_capability_vector_mapping_and_fallback():
    """Test CapabilityVector.get_capability_for_task() mapping and 0.0 fallback."""
    caps = _capabilities(code_ui=0.8, code_backend=0.2)
    
    # Known mapping
    assert caps.get_capability_for_task(TaskType.CODE_UI) == pytest.approx(0.8)
    assert caps.get_capability_for_task(TaskType.CODE_BACKEND) == pytest.approx(0.2)
    
    # Fallback for unknown task type
    bogus = cast(TaskType, "NOT_A_REAL_TASK")
    assert caps.get_capability_for_task(bogus) == pytest.approx(0.0)


def test_task_complexity_average_simple():
    """Test TaskComplexity.get_complexity_score() averages 5 dimensions."""
    tc = TaskComplexity(
        technical_complexity=1.0,
        novelty=1.0,
        safety_risk=1.0,
        context_requirement=1.0,
        interdependence=1.0,
        estimated_tokens=1000,
    )
    
    # Average of the five dimensions is 1.0
    assert tc.get_complexity_score() == pytest.approx(1.0)


def test_calculate_routing_score_formula():
    """Test ModelRouter.calculate_routing_score() formula execution."""
    caps = _capabilities(code_ui=0.8, latency_score=0.1, cost_score=0.1)
    model = ModelCapability(
        model_type=ModelType.CLAUDE_HAIKU,
        display_name="Dummy Model",
        capabilities=caps,
        avg_response_time_ms=100.0,
        error_rate=0.01,
        availability=0.9,
        cost_per_1k_tokens=2.0,
        tokens_per_minute_limit=1000,
        best_task_types=[TaskType.CODE_UI],
    )
    
    router = ModelRouter(
        available_models=[model],
        quality_weight=1.0,
        cost_weight=1.0,
        latency_weight=1.0,
    )
    
    # Use zero-complexity so quality = capability directly
    tc = TaskComplexity(
        technical_complexity=0.0,
        novelty=0.0,
        safety_risk=0.0,
        context_requirement=0.0,
        interdependence=0.0,
        estimated_tokens=100,
    )
    
    score = router.calculate_routing_score(
        model=model, task_type=TaskType.CODE_UI, complexity=tc
    )
    
    # Expected: quality(0.8 * 1.0) + cost_score(0.1) + latency_score(0.1) = 1.0
    assert score == pytest.approx(1.0, abs=1e-6)


def test_route_task_error_no_models():
    """Test ModelRouter.route_task() error: no models available."""
    router = ModelRouter(
        available_models=[],  # Empty list triggers error
        quality_weight=1.0,
        cost_weight=1.0,
        latency_weight=1.0,
    )
    
    tc = TaskComplexity(
        technical_complexity=0.0,
        novelty=0.0,
        safety_risk=0.0,
        context_requirement=0.0,
        interdependence=0.0,
        estimated_tokens=50,
    )
    
    with pytest.raises(ValueError, match="No models available"):
        router.route_task(task_type=TaskType.CODE_UI, complexity=tc, constraints=None)


def test_route_task_error_constraints_filter_all_models_out():
    """Test ModelRouter.route_task() error: constraints filter out all models."""
    caps = _capabilities(code_ui=0.9)
    model = ModelCapability(
        model_type=ModelType.GPT4O,
        display_name="Expensive Model",
        capabilities=caps,
        avg_response_time_ms=200.0,
        error_rate=0.02,
        availability=0.4,        # below min_availability threshold
        cost_per_1k_tokens=25.0, # above max_cost threshold
        tokens_per_minute_limit=500,
        best_task_types=[TaskType.CODE_UI],
    )
    
    router = ModelRouter(
        available_models=[model],
        quality_weight=1.0,
        cost_weight=1.0,
        latency_weight=1.0,
    )
    
    tc = TaskComplexity(
        technical_complexity=0.2,
        novelty=0.1,
        safety_risk=0.0,
        context_requirement=0.0,
        interdependence=0.0,
        estimated_tokens=50,
    )
    
    # Constraints that filter out the model
    constraints = {"max_cost": 5.0, "min_availability": 0.8}
    
    with pytest.raises(ValueError, match="No models satisfy"):
        router.route_task(task_type=TaskType.CODE_UI, complexity=tc, constraints=constraints)