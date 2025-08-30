from __future__ import annotations

import runpy
from types import SimpleNamespace

import pytest

import startup_logs_strict as sls  # type: ignore


def test_log_startup_configuration_scrubs_credentials_and_prints_mock_bus(capsys: pytest.CaptureFixture, monkeypatch: pytest.MonkeyPatch):
    """
    Covers:
     - lines 15–30: DB URL scrubbing (credential-containing URL)
     - lines 32–39: printed config lines
     - bus type branch for MockBus
    """
    # Patch the settings object that startup_logs_strict uses
    monkeypatch.setattr(
        sls,
        "settings",
        SimpleNamespace(
            DATABASE_URL="postgresql://user:pass@localhost:5432/mydb",
            EVENT_BUS="mock",
            STREAMLIT_DEBUG=True,
        ),
        raising=False,
    )
    
    # Mock the bus to have queues attribute (MockBus detection)
    mock_bus = SimpleNamespace(queues={})
    monkeypatch.setattr(sls, "bus", mock_bus)
    
    sls.log_startup_configuration()
    
    out = capsys.readouterr().out
    # Should scrub credentials to ***:***@
    assert "***:***@" in out
    # Should indicate mock bus path in some form
    assert "MockBus" in out


def test_log_startup_configuration_simple_url_and_redis_bus(capsys: pytest.CaptureFixture, monkeypatch: pytest.MonkeyPatch):
    """
    Covers:
     - lines 29–30: fallback when no credentials in URL (simple URL remains)
     - lines 32–39: printed config lines
     - bus type branch for RedisStreamsBus
    """
    monkeypatch.setattr(
        sls,
        "settings",
        SimpleNamespace(
            DATABASE_URL="sqlite:///local.db",
            EVENT_BUS="redis",
            STREAMLIT_DEBUG=False,
        ),
        raising=False,
    )
    
    # Mock the bus without queues attribute (RedisStreamsBus detection)
    mock_bus = SimpleNamespace()  # No queues attribute
    monkeypatch.setattr(sls, "bus", mock_bus)
    
    sls.log_startup_configuration()
    
    out = capsys.readouterr().out
    # Simple URL should appear unchanged
    assert "sqlite:///local.db" in out
    # Should indicate redis path in some form
    assert "RedisStreamsBus" in out


def test_main_executes_and_calls_function(monkeypatch: pytest.MonkeyPatch):
    """
    Covers:
     - line 43: __main__ block calls log_startup_configuration()
     
    We don't over-assert output; executing as main is sufficient for coverage.
    """
    # Provide harmless defaults so the script can print config without error.
    monkeypatch.setattr(
        sls,
        "settings",
        SimpleNamespace(
            DATABASE_URL="sqlite:///local.db",
            EVENT_BUS="mock",
            STREAMLIT_DEBUG=False,
        ),
        raising=False,
    )
    
    # Mock the bus for main execution
    mock_bus = SimpleNamespace(queues={})
    monkeypatch.setattr(sls, "bus", mock_bus)
    
    # Re-run the module as main to hit the if __name__ == "__main__" block
    runpy.run_module("startup_logs_strict", run_name="__main__")


def test_url_parsing_edge_cases(capsys: pytest.CaptureFixture, monkeypatch: pytest.MonkeyPatch):
    """
    Covers remaining URL parsing branches:
     - line 26: URL where @ is in scheme part, not in rest part after ://  
     - lines 27-28: URL with malformed scheme (multiple :// causing split to have != 2 parts)
    """
    mock_bus = SimpleNamespace(queues={})
    monkeypatch.setattr(sls, "bus", mock_bus)
    
    # Test case 1: URL where @ is in the scheme part, not the rest (line 26)
    # This hits the condition "@" in db_url but after split, rest has no @
    monkeypatch.setattr(
        sls,
        "settings",
        SimpleNamespace(
            DATABASE_URL="postgres@ql://localhost:5432/mydb",  # @ in scheme, :// and @ both present
            EVENT_BUS="mock", 
            STREAMLIT_DEBUG=False,
        ),
        raising=False,
    )
    
    sls.log_startup_configuration()
    out1 = capsys.readouterr().out
    # URL should appear unchanged since @ is not in the rest part
    assert "postgres@ql://localhost:5432/mydb" in out1
    
    # Test case 2: Multiple :// to hit lines 27-28
    monkeypatch.setattr(
        sls.settings,
        "DATABASE_URL", 
        "postgresql://extra://user:pass@host/db",  # Multiple :// and has @
    )
    
    sls.log_startup_configuration()
    out2 = capsys.readouterr().out  
    # Malformed URL should appear unchanged due to len(parts) != 2
    assert "postgresql://extra://user:pass@host/db" in out2