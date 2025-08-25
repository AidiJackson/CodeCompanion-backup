"""
Core settings for CodeCompanion with environment variable overrides.

Provides centralized configuration for:
- Demo delay timing control
- Feature flags for experimental functionality
- Environment-based overrides for development/production
"""

import os


class CodeCompanionSettings:
    """Centralized settings management for CodeCompanion."""

    def __init__(self):
        self._load_settings()

    def _load_settings(self):
        """Load settings from environment variables with sensible defaults."""
        # Demo delay configuration - controls asyncio.sleep in demo/simulation code
        self.DEMO_DELAY_SECONDS: float = float(os.getenv("CC_DEMO_DELAY", "0.0"))

        # Feature flags
        self.FEATURE_SAFE_CLEAN: bool = (
            os.getenv("CC_FEATURE_SAFE_CLEAN", "false").lower() == "true"
        )

        # Polling intervals (configurable for monitoring/background tasks)
        self.MONITORING_POLL_SECONDS: float = float(
            os.getenv("CC_MONITORING_POLL", "5.0")
        )
        self.HEALTH_CHECK_SECONDS: float = float(os.getenv("CC_HEALTH_CHECK", "10.0"))
        self.PARALLEL_CHECK_SECONDS: float = float(
            os.getenv("CC_PARALLEL_CHECK", "2.0")
        )

    def get_demo_delay(self, default_delay: float = 0.0) -> float:
        """
        Get demo delay duration, allowing for per-call defaults.

        Args:
            default_delay: Original delay duration from code (for reference)

        Returns:
            Configured delay duration (0.0 by default for speed)
        """
        return (
            self.DEMO_DELAY_SECONDS if self.DEMO_DELAY_SECONDS >= 0 else default_delay
        )


# Global settings instance
settings = CodeCompanionSettings()


def demo_sleep(original_delay: float) -> float:
    """
    Helper function to get configurable demo delay.

    Usage:
        # Replace: await asyncio.sleep(2.0)
        # With:    await asyncio.sleep(demo_sleep(2.0))

    Args:
        original_delay: The original hardcoded delay

    Returns:
        Configured delay (default 0.0 for speed)
    """
    return settings.get_demo_delay(original_delay)
