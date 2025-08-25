"""
API Health Monitoring and Status Dashboard

Provides real-time health checking and status monitoring for CodeCompanion API services.
Extracted from app.py to improve modularity and maintainability.
"""

import asyncio
import httpx
import streamlit as st
from datetime import datetime
from typing import Dict, Any


class APIHealthMonitor:
    """Monitors API health status and service availability."""

    def __init__(self, api_base: str = "http://0.0.0.0:5050"):
        self.api_base = api_base
        self._last_check = None
        self._cached_status = None
        self._cached_keys = None

    async def _ping(self) -> bool:
        """Check API health endpoint."""
        try:
            async with httpx.AsyncClient(timeout=2.0) as c:
                r = await c.get(f"{self.api_base}/health")
                return r.status_code == 200
        except Exception:
            return False

    async def _keys(self) -> Dict[str, Any]:
        """Check API keys status."""
        try:
            async with httpx.AsyncClient(timeout=2.0) as c:
                r = await c.get(f"{self.api_base}/keys")
                return r.json()
        except Exception:
            return {}

    def get_health_status(self) -> tuple[bool, Dict[str, Any]]:
        """Get current API health and keys status."""
        try:
            api_ok = asyncio.run(self._ping())
            keys_data = asyncio.run(self._keys())
            self._last_check = datetime.now()
            self._cached_status = api_ok
            self._cached_keys = keys_data
            return api_ok, keys_data
        except Exception:
            return False, {}

    def render_sidebar_status(self):
        """Render health status in sidebar."""
        api_ok, keys_data = self.get_health_status()

        st.sidebar.markdown(f"**API (5050)**: {'✅' if api_ok else '❌'}")
        st.sidebar.caption(
            f"Keys → Claude: {'✅' if keys_data.get('claude') else '❌'} | "
            f"GPT-4: {'✅' if keys_data.get('gpt4') else '❌'} | "
            f"Gemini: {'✅' if keys_data.get('gemini') else '❌'}"
        )


def render_basic_live_status():
    """Basic live status display for monitoring."""
    st.subheader("📊 Live Status Monitor")

    # Create health monitor
    monitor = APIHealthMonitor()
    api_ok, keys_data = monitor.get_health_status()

    # Status grid
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label="API Status", value="Online" if api_ok else "Offline", delta=None
        )

    with col2:
        active_keys = sum(1 for v in keys_data.values() if v)
        st.metric(label="Active Keys", value=f"{active_keys}/3", delta=None)

    with col3:
        current_time = datetime.now().strftime("%H:%M:%S")
        st.metric(label="Current Time", value=current_time, delta=None)

    with col4:
        if api_ok:
            st.success("🟢 System Ready")
        else:
            st.error("🔴 API Unavailable")

    # Auto-refresh control
    col1, col2 = st.columns([1, 3])
    with col1:
        auto_refresh = st.checkbox("Auto-refresh", value=True)
    with col2:
        if st.button("🔄 Refresh Now"):
            st.rerun()

    if auto_refresh:
        # Use configurable delay for auto-refresh
        from core.settings import settings

        refresh_delay = settings.MONITORING_POLL_SECONDS
        st.write(f"Auto-refreshing every {refresh_delay}s...")
        # NOTE: In production, this should use st.rerun() with proper timing
        # For now, we'll let the user manually refresh


def render_enhanced_monitoring_dashboard():
    """Enhanced monitoring dashboard with detailed metrics."""
    st.subheader("📊 Enhanced System Dashboard")

    monitor = APIHealthMonitor()
    api_ok, keys_data = monitor.get_health_status()

    # Main metrics row
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        status_color = "🟢" if api_ok else "🔴"
        st.metric("API Health", f"{status_color} {'OK' if api_ok else 'DOWN'}")

    with col2:
        key_status = []
        for service in ["claude", "gpt4", "gemini"]:
            if keys_data.get(service):
                key_status.append(f"✅ {service.upper()}")
            else:
                key_status.append(f"❌ {service.upper()}")
        st.write("**Service Keys:**")
        for status in key_status:
            st.write(status)

    with col3:
        st.metric(
            "Last Check",
            monitor._last_check.strftime("%H:%M:%S")
            if monitor._last_check
            else "Never",
        )

    with col4:
        uptime_color = "🟢" if api_ok else "🔴"
        st.metric(
            "System Status", f"{uptime_color} {'Operational' if api_ok else 'Down'}"
        )

    # Detailed status section
    with st.expander("🔍 Detailed Status", expanded=False):
        st.write("**API Endpoint Details:**")
        st.code(f"Base URL: {monitor.api_base}")
        st.write(f"Health Check: {'✅ Pass' if api_ok else '❌ Fail'}")
        st.write(f"Keys Endpoint: {'✅ Available' if keys_data else '❌ Unavailable'}")

        if keys_data:
            st.write("**Key Configuration:**")
            st.json(keys_data)

    # Control panel
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 1, 2])

    with col1:
        if st.button("🔄 Force Refresh"):
            # Clear cached data and refresh
            monitor._cached_status = None
            monitor._cached_keys = None
            st.rerun()

    with col2:
        if st.button("🧹 Clear Cache"):
            st.cache_data.clear()
            st.cache_resource.clear()
            st.success("✅ Cache cleared")

    with col3:
        st.write(f"🕐 Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


# Global monitor instance for use in main app
_global_monitor = None


def get_health_monitor() -> APIHealthMonitor:
    """Get or create the global health monitor instance."""
    global _global_monitor
    if _global_monitor is None:
        _global_monitor = APIHealthMonitor()
    return _global_monitor


# Backwards compatibility functions for app.py integration
async def _ping():
    """Legacy compatibility function."""
    monitor = get_health_monitor()
    return await monitor._ping()


async def _keys():
    """Legacy compatibility function."""
    monitor = get_health_monitor()
    return await monitor._keys()


def render_sidebar_health_status():
    """Render health status in sidebar (main app integration)."""
    monitor = get_health_monitor()
    monitor.render_sidebar_status()
