"""
Core orchestration system for multi-agent AI development.

Provides event-sourced orchestration, data-driven model routing, and structured
artifact handling for coordinated multi-agent workflows.
"""

from .orchestrator import (
    EventSourcedOrchestrator,
    WorkflowEvent,
    EventType,
    OrchestratorState,
)
from .router import DataDrivenRouter, RoutingContext, ModelSelection
# from .artifacts import ArtifactValidator, ArtifactHandler, ValidationResult  # Temporarily disabled

__version__ = "1.0.0"
__all__ = [
    # Orchestrator
    "EventSourcedOrchestrator",
    "WorkflowEvent",
    "EventType",
    "OrchestratorState",
    # Router
    "DataDrivenRouter",
    "RoutingContext",
    "ModelSelection",
    # Artifacts - temporarily disabled
    # "ArtifactValidator",
    # "ArtifactHandler",
    # "ValidationResult",
]
