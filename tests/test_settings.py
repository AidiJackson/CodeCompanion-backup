"""
Unit tests for core/settings.py module.

Tests environment variable overrides and default behavior.
"""

import os
import pytest
from unittest.mock import patch
from core.settings import CodeCompanionSettings, demo_sleep, settings


class TestCodeCompanionSettings:
    """Test the CodeCompanionSettings class."""

    def test_default_values(self):
        """Test that default values are set correctly."""
        # Create fresh instance to test defaults
        with patch.dict(os.environ, {}, clear=True):
            test_settings = CodeCompanionSettings()

            assert test_settings.DEMO_DELAY_SECONDS == 0.0
            assert test_settings.FEATURE_SAFE_CLEAN is False
            assert test_settings.MONITORING_POLL_SECONDS == 5.0
            assert test_settings.HEALTH_CHECK_SECONDS == 10.0
            assert test_settings.PARALLEL_CHECK_SECONDS == 2.0

    @patch.dict(os.environ, {"CC_DEMO_DELAY": "1.5"})
    def test_demo_delay_override(self):
        """Test CC_DEMO_DELAY environment variable override."""
        test_settings = CodeCompanionSettings()
        assert test_settings.DEMO_DELAY_SECONDS == 1.5

    @patch.dict(os.environ, {"CC_FEATURE_SAFE_CLEAN": "true"})
    def test_feature_flag_true(self):
        """Test CC_FEATURE_SAFE_CLEAN=true."""
        test_settings = CodeCompanionSettings()
        assert test_settings.FEATURE_SAFE_CLEAN is True

    @patch.dict(os.environ, {"CC_FEATURE_SAFE_CLEAN": "false"})
    def test_feature_flag_false(self):
        """Test CC_FEATURE_SAFE_CLEAN=false."""
        test_settings = CodeCompanionSettings()
        assert test_settings.FEATURE_SAFE_CLEAN is False

    @patch.dict(os.environ, {"CC_FEATURE_SAFE_CLEAN": "TRUE"})
    def test_feature_flag_case_insensitive(self):
        """Test feature flag is case insensitive."""
        test_settings = CodeCompanionSettings()
        assert test_settings.FEATURE_SAFE_CLEAN is True

    @patch.dict(os.environ, {"CC_MONITORING_POLL": "3.0"})
    def test_monitoring_poll_override(self):
        """Test CC_MONITORING_POLL environment variable override."""
        test_settings = CodeCompanionSettings()
        assert test_settings.MONITORING_POLL_SECONDS == 3.0

    @patch.dict(os.environ, {"CC_HEALTH_CHECK": "15.0"})
    def test_health_check_override(self):
        """Test CC_HEALTH_CHECK environment variable override."""
        test_settings = CodeCompanionSettings()
        assert test_settings.HEALTH_CHECK_SECONDS == 15.0

    @patch.dict(os.environ, {"CC_PARALLEL_CHECK": "1.0"})
    def test_parallel_check_override(self):
        """Test CC_PARALLEL_CHECK environment variable override."""
        test_settings = CodeCompanionSettings()
        assert test_settings.PARALLEL_CHECK_SECONDS == 1.0

    def test_get_demo_delay_with_default(self):
        """Test get_demo_delay method with default setting."""
        with patch.dict(os.environ, {}, clear=True):
            test_settings = CodeCompanionSettings()
            # Should return configured delay (0.0) not the original
            assert test_settings.get_demo_delay(2.5) == 0.0

    @patch.dict(os.environ, {"CC_DEMO_DELAY": "1.0"})
    def test_get_demo_delay_with_override(self):
        """Test get_demo_delay method with environment override."""
        test_settings = CodeCompanionSettings()
        # Should return configured delay (1.0) not the original
        assert test_settings.get_demo_delay(2.5) == 1.0

    @patch.dict(os.environ, {"CC_DEMO_DELAY": "-1"})
    def test_get_demo_delay_negative_uses_original(self):
        """Test that negative CC_DEMO_DELAY uses original delay."""
        test_settings = CodeCompanionSettings()
        # Negative value should return the original delay
        assert test_settings.get_demo_delay(2.5) == 2.5

    @patch.dict(
        os.environ,
        {
            "CC_DEMO_DELAY": "2.0",
            "CC_FEATURE_SAFE_CLEAN": "true",
            "CC_MONITORING_POLL": "7.5",
        },
    )
    def test_multiple_overrides(self):
        """Test multiple environment variable overrides."""
        test_settings = CodeCompanionSettings()
        assert test_settings.DEMO_DELAY_SECONDS == 2.0
        assert test_settings.FEATURE_SAFE_CLEAN is True
        assert test_settings.MONITORING_POLL_SECONDS == 7.5
        # Non-overridden values should remain default
        assert test_settings.HEALTH_CHECK_SECONDS == 10.0


class TestDemoSleepFunction:
    """Test the demo_sleep helper function."""

    def test_demo_sleep_default(self):
        """Test demo_sleep with default settings."""
        with patch.dict(os.environ, {}, clear=True):
            # Recreate settings to get fresh env

            with patch("core.settings.settings") as mock_settings:
                mock_settings.get_demo_delay.return_value = 0.0
                result = demo_sleep(2.0)
                assert result == 0.0

    def test_demo_sleep_with_override(self):
        """Test demo_sleep with environment override."""
        with patch.dict(os.environ, {"CC_DEMO_DELAY": "1.5"}):
            # Create fresh settings instance for this test
            test_settings = CodeCompanionSettings()
            with patch("core.settings.settings", test_settings):
                result = demo_sleep(3.0)
                # Should return the configured delay, not the original
                assert result == 1.5

    def test_demo_sleep_preserves_original_reference(self):
        """Test that demo_sleep passes original delay for reference."""
        with patch("core.settings.settings") as mock_settings:
            mock_settings.get_demo_delay.return_value = 0.5

            result = demo_sleep(2.0)

            # Should call get_demo_delay with original value
            mock_settings.get_demo_delay.assert_called_once_with(2.0)
            assert result == 0.5


class TestGlobalSettingsInstance:
    """Test the global settings instance."""

    def test_global_settings_exists(self):
        """Test that global settings instance exists."""

        assert settings is not None
        assert isinstance(settings, CodeCompanionSettings)

    def test_settings_singleton_behavior(self):
        """Test that settings behaves like a singleton."""
        from core.settings import settings as settings1
        from core.settings import settings as settings2

        # Should be the same instance
        assert settings1 is settings2


class TestEnvironmentIntegration:
    """Integration tests with actual environment variables."""

    def test_fast_demo_mode(self):
        """Test fast demo mode (CC_DEMO_DELAY=0)."""
        with patch.dict(os.environ, {"CC_DEMO_DELAY": "0"}):
            test_settings = CodeCompanionSettings()
            with patch("core.settings.settings", test_settings):
                assert demo_sleep(1.0) == 0.0
                assert demo_sleep(2.5) == 0.0
                assert demo_sleep(0.5) == 0.0

    def test_slow_demo_mode(self):
        """Test slow demo mode with custom delay."""
        with patch.dict(os.environ, {"CC_DEMO_DELAY": "0.1"}):
            test_settings = CodeCompanionSettings()
            with patch("core.settings.settings", test_settings):
                assert demo_sleep(1.0) == 0.1
                assert demo_sleep(2.5) == 0.1

    def test_original_timing_mode(self):
        """Test original timing mode (CC_DEMO_DELAY=-1)."""
        with patch.dict(os.environ, {"CC_DEMO_DELAY": "-1"}):
            test_settings = CodeCompanionSettings()
            with patch("core.settings.settings", test_settings):
                assert demo_sleep(1.0) == 1.0
                assert demo_sleep(2.5) == 2.5
                assert demo_sleep(0.5) == 0.5

    def test_cleanup_feature_flag(self):
        """Test safe cleanup feature flag."""
        with patch.dict(os.environ, {"CC_FEATURE_SAFE_CLEAN": "true"}):
            test_settings = CodeCompanionSettings()
            assert test_settings.FEATURE_SAFE_CLEAN is True

        with patch.dict(os.environ, {"CC_FEATURE_SAFE_CLEAN": "false"}):
            test_settings = CodeCompanionSettings()
            assert test_settings.FEATURE_SAFE_CLEAN is False


if __name__ == "__main__":
    pytest.main([__file__])
