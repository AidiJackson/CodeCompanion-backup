import pytest
from settings import Settings  # type: ignore


def test_scrub_url_exception_path():
    """Hit the exception handler in scrub_url() (lines 33–35)."""

    class Boom:
        # Using a non-iterable here makes `'://' in val` raise TypeError,
        # which is swallowed by `except Exception: pass` and the original value is returned.
        pass

    s = Settings()
    val = Boom()
    out = s.scrub_url(val)  # type: ignore[arg-type]
    assert out is val


def test_should_use_real_api_simulation_mode_branch_false():
    """Cover lines 50–52: SIMULATION_MODE short-circuits to False."""
    # Create settings with SIMULATION_MODE=True and some API key to ensure models are available
    s = Settings(SIMULATION_MODE=True, USE_REAL_API=True, OPENAI_API_KEY="fake-key")
    # Even though USE_REAL_API=True and we have an API key, SIMULATION_MODE should short-circuit to False
    assert s.should_use_real_api() is False


def test_should_use_real_api_true_when_models_available(monkeypatch: pytest.MonkeyPatch):
    """
    Hit line 52 in should_use_real_api():
    return self.USE_REAL_API and any(self.get_available_models().values())
    
    with SIMULATION_MODE=False, USE_REAL_API=True, and at least one available model.
    """
    s = Settings(SIMULATION_MODE=False, USE_REAL_API=True, OPENAI_API_KEY="fake-key")
    # Mock get_available_models on the Settings class to return at least one truthy model
    monkeypatch.setattr(Settings, "get_available_models", lambda self: {"gpt4": True}, raising=False)
    assert s.should_use_real_api() is True