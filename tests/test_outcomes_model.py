from datetime import datetime
from typing import Any

import pytest
from pydantic import ValidationError

from schemas.outcomes import TaskOutcome  # type: ignore
from schemas.routing import TaskComplexity, ModelType, TaskType  # type: ignore


def test_task_outcome_happy_path_instantiation():
    """
    Cover the minimal, valid construction of TaskOutcome.
    This hits the whole module (no validators present) and checks defaulted fields.
    """
    # Pick any valid enum members without hard-coding names.
    model_used = next(iter(ModelType))
    task_type = next(iter(TaskType))
    
    complexity = TaskComplexity(
        technical_complexity=0.2,
        novelty=0.1,
        safety_risk=0.0,
        context_requirement=0.3,
        interdependence=0.1,
        estimated_tokens=123,
    )
    
    outcome = TaskOutcome(
        task_id="T-123",
        model_used=model_used,
        task_type=task_type,
        complexity=complexity,
        success=True,
        quality_score=0.9,      # within [0,1]
        execution_time=1.23,    # seconds
        token_usage=456,        # non-negative
        cost=0.12,              # non-negative
        # context omitted -> defaults to {}
        # error_type omitted -> defaults to None
        # timestamp omitted -> defaults to now
    )
    
    # Defaults/materialized values
    assert isinstance(outcome.timestamp, datetime)
    assert outcome.context == {}
    assert outcome.error_type is None
    assert outcome.success is True
    assert outcome.quality_score == pytest.approx(0.9)


def test_task_outcome_quality_score_out_of_bounds_raises():
    """
    If quality_score is constrained to [0,1], out-of-range should raise a ValidationError.
    This exercises field constraints, if defined.
    """
    model_used = next(iter(ModelType))
    task_type = next(iter(TaskType))
    
    complexity = TaskComplexity(
        technical_complexity=0.0,
        novelty=0.0,
        safety_risk=0.0,
        context_requirement=0.0,
        interdependence=0.0,
        estimated_tokens=1,
    )
    
    with pytest.raises(ValidationError):
        TaskOutcome(
            task_id="T-err",
            model_used=model_used,
            task_type=task_type,
            complexity=complexity,
            success=True,
            quality_score=1.5,   # invalid if le=1.0 is enforced
            execution_time=0.1,
            token_usage=1,
            cost=0.01,
        )