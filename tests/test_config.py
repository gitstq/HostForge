"""Tests for HostForge configuration module."""

import os
import tempfile
import pytest
from hostforge.config import ConfigManager, HostForgeConfig


class TestConfigManager:
    """Test ConfigManager functionality."""

    def test_generate_default_config(self, tmp_path):
        """Test default config file generation."""
        config_path = str(tmp_path / "hostforge.yaml")
        ConfigManager.generate_default_config(config_path)
        assert os.path.exists(config_path)

        with open(config_path, "r") as f:
            content = f.read()
        assert "hostforge:" in content
        assert "routes:" in content

    def test_load_config(self, tmp_path):
        """Test config loading from file."""
        config_path = str(tmp_path / "hostforge.yaml")
        ConfigManager.generate_default_config(config_path)

        mgr = ConfigManager(config_path)
        config = mgr.config

        assert isinstance(config, HostForgeConfig)
        assert config.port == 443
        assert config.tld == "localhost"
        assert config.ssl.enabled is True
        assert config.auto_discover.enabled is True

    def test_load_custom_config(self, tmp_path):
        """Test loading custom configuration values."""
        config_content = """
hostforge:
  port: 8443
  tld: test
  ssl:
    enabled: false
routes:
  myapp:
    target: http://localhost:3000
    description: "Test app"
"""
        config_path = str(tmp_path / "custom.yaml")
        with open(config_path, "w") as f:
            f.write(config_content)

        mgr = ConfigManager(config_path)
        config = mgr.config

        assert config.port == 8443
        assert config.tld == "test"
        assert config.ssl.enabled is False
        assert "myapp" in config.routes

    def test_get_route(self, tmp_path):
        """Test route retrieval."""
        config_content = """
routes:
  app1:
    target: http://localhost:3000
  app2:
    target: http://localhost:8080
"""
        config_path = str(tmp_path / "routes.yaml")
        with open(config_path, "w") as f:
            f.write(config_content)

        mgr = ConfigManager(config_path)
        route = mgr.get_route("app1")

        assert route is not None
        assert route["target"] == "http://localhost:3000"
        assert mgr.get_route("nonexistent") is None

    def test_default_config_without_file(self):
        """Test default config when no file exists."""
        mgr = ConfigManager(config_path=None)
        config = mgr.config

        assert config.port == 443
        assert config.host == "0.0.0.0"
        assert config.tld == "localhost"


class TestHostForgeConfig:
    """Test HostForgeConfig dataclass."""

    def test_default_values(self):
        """Test default configuration values."""
        config = HostForgeConfig()
        assert config.port == 443
        assert config.host == "0.0.0.0"
        assert config.tld == "localhost"
        assert config.ssl.enabled is True
        assert config.auto_discover.enabled is True
        assert config.auto_discover.scan_interval == 10
