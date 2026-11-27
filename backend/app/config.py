"""Runtime configuration and Phase 6 feature flags for Nivesh Rakshak backend."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Immutable application settings loaded from environment variables."""

    service_name: str = "nivesh-rakshak-api"
    version: str = "0.1.0"
    phase: str = "phase-6"
    environment: str = os.getenv("ENVIRONMENT", "development")
    backend_port: int = int(os.getenv("BACKEND_PORT", "8000"))
    enable_pump_and_dump_panel: bool = (
        os.getenv("ENABLE_PUMP_AND_DUMP_PANEL", "true").lower() == "true"
    )
    enable_screenshot_check: bool = (
        os.getenv("ENABLE_SCREENSHOT_CHECK", "true").lower() == "true"
    )
    enable_website_apk_scanner: bool = (
        os.getenv("ENABLE_WEBSITE_APK_SCANNER", "true").lower() == "true"
    )
    enable_opt_in_pattern_graph: bool = (
        os.getenv("ENABLE_OPT_IN_PATTERN_GRAPH", "false").lower() == "true"
    )
    enable_trend_dashboard: bool = (
        os.getenv("ENABLE_TREND_DASHBOARD", "true").lower() == "true"
    )
    enable_learn_mode: bool = (
        os.getenv("ENABLE_LEARN_MODE", "true").lower() == "true"
    )
    enable_family_guardian: bool = (
        os.getenv("ENABLE_FAMILY_GUARDIAN", "true").lower() == "true"
    )
    enable_bot_webhooks: bool = (
        os.getenv("ENABLE_BOT_WEBHOOKS", "false").lower() == "true"
    )


def get_settings() -> Settings:
    """Return runtime settings from the current process environment."""
    return Settings()
