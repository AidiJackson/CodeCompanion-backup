from typing import Any
import pytest
from pydantic import ValidationError

# Import Pydantic models under test
from schemas.artifacts import SpecDoc, DesignDoc, CodePatch, TestPlan, Runbook  # type: ignore


def test_specdoc_validate_structured_items_raises():
    """
    Cover line ~81: validate_structured_items() raising for malformed SpecDoc items.
    Provide wrong shapes for requirements/risks to trigger ValueError inside validator.
    """
    bad = {
        "artifact_id": "test-1",
        "created_by": "test-agent",
        "title": "Test Spec",
        "objective": "Test objective",
        "acceptance_criteria": ["test"],
        "requirements": [{"no_id": True}],  # malformed entry
        "risks": [{"bad": "x"}],            # malformed entry
    }
    with pytest.raises(ValidationError):
        SpecDoc(**bad)  # type: ignore[arg-type]


def test_designdoc_validate_design_items_raises():
    """
    Cover line ~121: validate_design_items() raises for malformed components.
    """
    bad = {
        "artifact_id": "test-2",
        "created_by": "test-agent",
        "title": "Design",
        "overview": "Test overview",
        "components": [{"broken": True}],  # malformed
    }
    with pytest.raises(ValidationError):
        DesignDoc(**bad)  # type: ignore[arg-type]


def test_codepatch_validate_files_raises():
    """
    Cover line ~156: validate_files() raises for malformed file change items.
    """
    bad = {
        "artifact_id": "test-3",
        "created_by": "test-agent",
        "title": "Patch",
        "description": "Test patch",
        "diff_unified": "test diff",
        "language": "python",
        "files_changed": [{"no_filename": True}],  # malformed
    }
    with pytest.raises(ValidationError):
        CodePatch(**bad)  # type: ignore[arg-type]


def test_testplan_validate_test_cases_raises():
    """
    Cover lines ~189–195: validate_test_cases() raises for malformed test case entries.
    """
    bad = {
        "artifact_id": "test-4",
        "created_by": "test-agent",
        "title": "Plan",
        "scope": "Test scope",
        "test_strategy": "Test strategy",
        "test_cases": [{"oops": "x"}],  # malformed
    }
    with pytest.raises(ValidationError):
        TestPlan(**bad)  # type: ignore[arg-type]


def test_runbook_validate_procedures_raises_two_paths():
    """
    Cover lines ~255–263: validate_procedures() has two validation paths:
      (a) malformed procedure dicts,
      (b) 'steps' present but wrong type (should be list-like).
    Exercise both with two instantiations.
    """
    # (a) malformed procedure entry
    bad_a = {
        "artifact_id": "test-5a",
        "created_by": "test-agent",
        "title": "Runbook A",
        "overview": "Test overview",
        "procedures": [{"oops": 1}],  # malformed
    }
    with pytest.raises(ValidationError):
        Runbook(**bad_a)  # type: ignore[arg-type]

    # (b) steps present but not a list -> hit the 'steps type' branch
    bad_b = {
        "artifact_id": "test-5b",
        "created_by": "test-agent",
        "title": "Runbook B",
        "overview": "Test overview",
        "procedures": [{"id": "p1", "name": "Proc", "steps": "not-a-list"}],  # steps wrong type
    }
    with pytest.raises(ValidationError):
        Runbook(**bad_b)  # type: ignore[arg-type]