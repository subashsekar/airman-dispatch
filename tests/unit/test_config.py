"""Unit tests for configuration."""

import pytest
from src.config import get_settings, Settings


class TestConfig:
    def test_settings_singleton(self):
        settings1 = get_settings()
        settings2 = get_settings()
        assert settings1 is settings2
    
    def test_default_settings(self):
        settings = Settings()
        assert settings.api_title == "AIRMAN Dispatch Agent"
        assert settings.api_version == "1.0.0"
        assert settings.weather_cache_ttl == 1800
    
    def test_database_url_format(self):
        settings = Settings()
        assert "postgresql" in settings.database_url
