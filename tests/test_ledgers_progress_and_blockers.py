from datetime import datetime
import pytest
from schemas.ledgers import (  # type: ignore
    WorkItem,
    TaskLedger,
    ProgressLedger,
    TaskStatus,
)
from schemas.artifacts import ArtifactType  # type: ignore


def _valid_acceptance_tests():
    """Minimal valid shape to satisfy TaskLedger validators"""
    return [{"test_id": "A1", "description": "desc", "criteria": "crit"}]


def test_taskledger_calculate_progress_branches():
    """Test both branches of TaskLedger.calculate_progress()"""
    
    # Branch 1: empty work_items returns existing progress_percentage (lines 158–159)
    tl_empty = TaskLedger(
        task_id="T-EMPTY",
        title="Empty",
        goal="none",
        description="no items",
        acceptance_tests=_valid_acceptance_tests(),
        success_criteria=["ok"],
        expected_artifacts=[ArtifactType.CODE_PATCH],
        work_items=[],
        progress_percentage=42.5,
    )
    assert tl_empty.calculate_progress() == pytest.approx(42.5)
    
    # Branch 2: non-empty work_items computes percentage (lines 161–164)
    wi_done = WorkItem(item_id="WI-1", title="done", description="d", status=TaskStatus.COMPLETED)
    wi_pending = WorkItem(item_id="WI-2", title="todo", description="d")  # defaults to PENDING
    
    tl = TaskLedger(
        task_id="T-CALC",
        title="Calc",
        goal="compute",
        description="has items",
        acceptance_tests=_valid_acceptance_tests(),
        success_criteria=["ok"],
        expected_artifacts=[ArtifactType.CODE_PATCH],
        work_items=[wi_done, wi_pending],
    )
    
    # 1 of 2 items completed → 50.0%
    assert tl.calculate_progress() == pytest.approx(50.0, abs=1e-6)


def test_progressledger_blockers_happy_path_and_update_metrics():
    """Test ProgressLedger blockers validator happy path and update_metrics()"""
    
    # Valid blockers hit validator happy path (line 241 return v)
    blockers = [
        {"blocker_id": "B1", "description": "desc", "severity": "high", "affected_items": ["WI-2"]}
    ]
    
    items = [
        WorkItem(item_id="WI-1", title="done", description="d", status=TaskStatus.COMPLETED),
        WorkItem(item_id="WI-2", title="wip", description="d", status=TaskStatus.IN_PROGRESS),
        WorkItem(item_id="WI-3", title="blocked", description="d", status=TaskStatus.BLOCKED),
    ]
    
    pl = ProgressLedger(  # instantiation exercises validate_blockers happy path
        ledger_id="L-1",
        project_id="P-1",
        title="Progress",
        work_items=items,
        blockers=blockers,
    )
    
    assert len(pl.blockers) == 1
    
    # Call update_metrics() to execute lines 245–255 (counts and timestamp update)
    pl.update_metrics()
    
    # Check that update_metrics() properly updated the counters
    assert pl.total_items == 3
    assert pl.completed_items == 1
    assert pl.in_progress_items == 1 
    assert pl.blocked_items == 1
    assert isinstance(pl.last_updated, datetime)