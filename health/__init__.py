"""
Health monitoring package for CodeCompanion.

Provides API health checking, status monitoring, and service availability tracking.
"""

from .api_monitor import (
    APIHealthMonitor,
    get_health_monitor,
    render_basic_live_status,
    render_enhanced_monitoring_dashboard,
    render_sidebar_health_status,
    _ping,  # Legacy compatibility
    _keys,  # Legacy compatibility
)

__all__ = [
    "APIHealthMonitor",
    "get_health_monitor",
    "render_basic_live_status",
    "render_enhanced_monitoring_dashboard",
    "render_sidebar_health_status",
    "_ping",
    "_keys",
]
