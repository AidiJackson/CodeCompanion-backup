from typing import Any
import pytest
from pydantic import ValidationError

from schemas.ledgers import WorkItem, TaskLedger, ProgressLedger, MemoryIndex  # type: ignore


def test_workitem_effort_validator_raises_on_non_positive():
    """
    Covers lines ~64–69: WorkItem @validator("estimated_effort","actual_effort") -> ValueError if <= 0
    """
    with pytest.raises(ValidationError):
        WorkItem(
            item_id="WI-1",
            title="Bad Effort",
            description="effort must be positive",
            estimated_effort=0,   # invalid
            actual_effort=-1,     # invalid
        )


def test_taskledger_acceptance_tests_validator_raises():
    """
    Covers lines ~136–145: TaskLedger acceptance_tests must have required fields.
    """
    with pytest.raises(ValidationError):
        TaskLedger(
            task_id="T-1",
            title="Task",
            goal="Ship",
            description="desc",
            # malformed acceptance_tests (missing required keys: test_id, description, criteria)
            acceptance_tests=[{"id": "nope"}],  # invalid
            success_criteria=["OK"],
            expected_artifacts=[],
        )


def test_taskledger_risks_validator_raises():
    """
    Covers lines ~147–154: TaskLedger risks must have required fields.
    (Provide valid acceptance_tests so we isolate the risks validator.)
    """
    with pytest.raises(ValidationError):
        TaskLedger(
            task_id="T-2",
            title="Task",
            goal="Ship",
            description="desc",
            acceptance_tests=[{"test_id": "A1", "description": "d", "criteria": "c"}],  # valid
            # malformed risks (missing required keys: risk_id, description, probability, impact)
            risks=[{"id": "nope"}],  # invalid
            success_criteria=["OK"],
            expected_artifacts=[],
        )


def test_progressledger_blockers_validator_raises():
    """
    Covers lines ~232–241: ProgressLedger blockers must have required fields.
    """
    with pytest.raises(ValidationError):
        ProgressLedger(
            ledger_id="L-1",
            project_id="P-1",
            title="Progress",
            # malformed blockers (missing: blocker_id, description, severity, affected_items)
            blockers=[{"id": "nope"}],  # invalid
        )


def test_memoryindex_utils_cover_utilization_and_cleanup():
    """
    Covers lines ~305–314: MemoryIndex.get_storage_utilization() and .needs_cleanup().
    Use the exact field names from the model.
    """
    mi = MemoryIndex(
        index_id="IDX-1", 
        project_id="P-1",
        storage_budget_mb=100.0,
        current_storage_mb=25.0,
        auto_compress_threshold_mb=50.0
    )

    # Call get_storage_utilization() - should return (25.0 / 100.0) * 100.0 = 25.0
    util = mi.get_storage_utilization()
    assert isinstance(util, (int, float))
    assert util == 25.0

    # Call needs_cleanup() - should return False since:
    # - current_storage_mb (25.0) <= auto_compress_threshold_mb (50.0)  
    # - get_storage_utilization() (25.0) <= 80.0
    needs = mi.needs_cleanup()
    assert isinstance(needs, bool)
    assert needs is False

    # Test the cleanup trigger by setting high current storage
    mi.current_storage_mb = 90.0  # This should trigger both conditions
    assert mi.needs_cleanup() is True