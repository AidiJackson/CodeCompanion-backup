from __future__ import annotations

import runpy
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch
import logging

import pytest

import startup_logs


class _DummyClient:
    def __init__(self, ok: bool = True, raise_on_ping: bool = False):
        self._ok = ok
        self._raise = raise_on_ping

    def ping(self) -> bool:
        if self._raise:
            raise RuntimeError("redis not reachable")
        return self._ok


class _DummyRedisOK:
    """Dummy redis module where both from_url() and Redis() ping successfully."""
    
    @staticmethod
    def from_url(url: str, **_: object) -> _DummyClient:
        return _DummyClient(ok=True, raise_on_ping=False)

    class Redis:  # fallback path used when no REDIS_URL is set
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        def ping(self) -> bool:
            return True


class _DummyRedisFailLocal:
    """Dummy redis where from_url fails when connecting to localhost:6379."""
    
    @staticmethod
    def from_url(url: str, **_: object) -> _DummyClient:
        # The validation code tries to connect to "redis://localhost:6379"
        if "localhost:6379" in url:
            return _DummyClient(ok=False, raise_on_ping=True)  # This will fail on ping
        return _DummyClient(ok=True, raise_on_ping=False)

    class Redis:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        def ping(self) -> bool:
            raise RuntimeError("redis localhost down")


def _install_dummy_redis(monkeypatch: pytest.MonkeyPatch, dummy_module: object) -> None:
    """Ensure our dummy 'redis' is used when startup_logs imports it."""
    monkeypatch.setitem(sys.modules, "redis", dummy_module)  # module-level replacement


def _set_models(mock_settings, truthy: bool) -> None:
    """Set the models return value on the mock settings."""
    mock_settings.get_available_models = lambda: {"claude": truthy, "gpt-4": truthy, "gemini": truthy}


def _setup_basic_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set up basic required settings attributes."""
    # Create a mock settings object with all needed attributes and methods
    mock_settings = Mock()
    mock_settings.EVENT_BUS = "redis"
    mock_settings.REDIS_URL = "redis://localhost:6379/0"
    mock_settings.HOST = "localhost"
    mock_settings.PORT = 8501
    mock_settings.STREAMLIT_DEBUG = False
    
    # Mock the required methods
    mock_settings.scrub_url = lambda url: url.replace("password", "***")
    mock_settings.get_database_url = lambda: "postgresql://user:password@localhost/test"
    mock_settings.get_redis_url = lambda: "redis://localhost:6379/0"
    mock_settings.get_available_models = lambda: {"claude": True, "gpt-4": True, "gemini": True}
    
    # Replace the settings in the startup_logs module
    monkeypatch.setattr(startup_logs, "settings", mock_settings)


def test_redis_success_path_and_info_logs(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture):
    """
    Covers:
     - lines 32–33: client.ping() success + redis_connected=True
     - lines 50–63: subsequent info logs after successful checks
    """
    _install_dummy_redis(monkeypatch, _DummyRedisOK())
    _setup_basic_settings(monkeypatch)
    
    # Get the mock settings and configure for happy path
    mock_settings = startup_logs.settings
    mock_settings.EVENT_BUS = "redis"
    mock_settings.REDIS_URL = "redis://localhost:6379/0"
    _set_models(mock_settings, truthy=True)
    
    caplog.set_level(logging.INFO)
    
    # Run the functions directly to hit the paths
    startup_logs.log_system_startup()
    startup_logs.validate_critical_config()
    
    # If we get here without exception, happy path executed. Check some logs were created.
    assert any(rec.levelno <= logging.INFO for rec in caplog.records)


def test_invalid_event_bus_raises_runtimeerror(monkeypatch: pytest.MonkeyPatch):
    """
    Covers:
     - line 80: invalid EVENT_BUS error
     - lines 102–106: critical path raising RuntimeError when errors exist
    """
    _install_dummy_redis(monkeypatch, _DummyRedisOK())
    _setup_basic_settings(monkeypatch)
    
    # Get the mock settings and configure for invalid EVENT_BUS
    mock_settings = startup_logs.settings
    mock_settings.EVENT_BUS = "not-a-bus"  # Invalid value
    mock_settings.REDIS_URL = "redis://localhost:6379/0"
    _set_models(mock_settings, truthy=True)
    
    with pytest.raises(RuntimeError):
        startup_logs.validate_critical_config()


def test_redis_validation_failure_path(monkeypatch: pytest.MonkeyPatch):
    """
    Covers:
     - lines 84–91: REDIS_URL missing + localhost ping failure
     - lines 102–106: critical RuntimeError from accumulated errors
    """
    _install_dummy_redis(monkeypatch, _DummyRedisFailLocal())
    _setup_basic_settings(monkeypatch)
    
    # Get the mock settings and configure for Redis failure
    mock_settings = startup_logs.settings
    mock_settings.EVENT_BUS = "redis"
    mock_settings.REDIS_URL = ""  # Missing/empty REDIS_URL triggers localhost fallback
    _set_models(mock_settings, truthy=True)
    
    with pytest.raises(RuntimeError):
        startup_logs.validate_critical_config()


def test_no_models_available_warns(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture):
    """
    Covers:
     - line 98: warning when no models are available
     - ensures overall flow does not raise when only a warning is present
    """
    _install_dummy_redis(monkeypatch, _DummyRedisOK())
    _setup_basic_settings(monkeypatch)
    
    # Get the mock settings and configure for no models
    mock_settings = startup_logs.settings
    mock_settings.EVENT_BUS = "redis"
    mock_settings.REDIS_URL = "redis://localhost:6379/0"
    _set_models(mock_settings, truthy=False)  # No models available
    
    caplog.set_level(logging.WARNING)
    
    # Should not raise; we just expect at least one WARNING record
    startup_logs.validate_critical_config()
    
    assert any(rec.levelno == logging.WARNING for rec in caplog.records)


def test_main_block_execution(monkeypatch: pytest.MonkeyPatch):
    """
    Covers:
     - lines 113–117: the if __name__ == "__main__" block
    """
    _install_dummy_redis(monkeypatch, _DummyRedisOK())
    _setup_basic_settings(monkeypatch)
    
    # Get the mock settings and configure for success
    mock_settings = startup_logs.settings
    mock_settings.EVENT_BUS = "redis"
    mock_settings.REDIS_URL = "redis://localhost:6379/0"
    _set_models(mock_settings, truthy=True)
    
    # Use runpy to execute the main block
    runpy.run_module("startup_logs", run_name="__main__")


def test_log_startup_warnings(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture):
    """
    Covers:
     - line 56: Redis connection failed warning in log_system_startup()
     - line 59: No AI models warning in log_system_startup()
    """
    # Create a redis module that fails ping during log_system_startup
    class _DummyRedisFail:
        @staticmethod
        def from_url(url: str, **_: object) -> _DummyClient:
            return _DummyClient(ok=False, raise_on_ping=True)
    
    _install_dummy_redis(monkeypatch, _DummyRedisFail())
    _setup_basic_settings(monkeypatch)
    
    # Get the mock settings and configure for Redis failure and no models
    mock_settings = startup_logs.settings
    mock_settings.EVENT_BUS = "redis"
    mock_settings.REDIS_URL = "redis://localhost:6379/0"  # URL exists but connection fails
    _set_models(mock_settings, truthy=False)  # No models available
    
    caplog.set_level(logging.WARNING)
    
    # Run log_system_startup which should hit both warning paths
    startup_logs.log_system_startup()
    
    # Check that both warnings were logged
    warning_messages = [rec.message for rec in caplog.records if rec.levelno == logging.WARNING]
    assert any("Redis event bus configured but connection failed" in msg for msg in warning_messages)
    assert any("No AI model API keys detected" in msg for msg in warning_messages)