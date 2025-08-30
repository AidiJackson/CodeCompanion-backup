from schemas.artifacts import TestPlan, Runbook  # type: ignore


def test_testplan_happy_path_returns_v():
    """Construct a valid TestPlan so validate_test_cases() returns v (line ~195)."""
    test_cases = [
        {
            "id": "TC-1",
            "name": "opens homepage",
            "description": "ensure landing page renders",
            "steps": ["open /", "assert title"],
            "expected_result": "landing page visible",
        }
    ]
    
    tp = TestPlan(
        artifact_id="test-plan-1",
        created_by="test-agent",
        title="Plan",
        scope="homepage testing",
        test_strategy="manual testing",
        test_cases=test_cases,
        success_criteria=["all tests pass"],
    )
    
    # If validation succeeded, the instance exists and preserves the list
    assert len(tp.test_cases) == 1


def test_runbook_happy_path_returns_v():
    """Construct a valid Runbook so validate_procedures() returns v (line ~263)."""
    procedures = [
        {
            "id": "RB-1",
            "name": "restart service",
            "steps": ["ssh host", "systemctl restart svc", "check status"],
        }
    ]
    
    rb = Runbook(
        artifact_id="runbook-1",
        created_by="test-agent",
        title="Ops Runbook",
        purpose="Service restart procedures",
        procedures=procedures,
    )
    
    # If validation succeeded, the instance exists and preserves the list
    assert len(rb.procedures) == 1