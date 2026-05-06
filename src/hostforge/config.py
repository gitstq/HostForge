"""
Configuration management module.
Handles YAML config loading, validation, and hot-reload.
"""

import os
import yaml
import time
import threading
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field


DEFAULT_CONFIG = {
    "hostforge": {
        "port": 443,
        "host": "0.0.0.0",
        "tld": "localhost",
        "ssl": {
            "enabled": True,
            "cert_dir": "~/.hostforge/certs",
            "ca_validity_days": 3650,
            "cert_validity_days": 365,
        },
        "log": {
            "enabled": True,
            "level": "INFO",
            "file": None,
        },
        "auto_discover": {
            "enabled": True,
            "scan_interval": 10,
            "common_ports": [3000, 3001, 5173, 5174, 8080, 8443, 4173, 4200, 4000, 5000, 9000],
        },
        "access_log": {
            "enabled": True,
            "max_entries": 1000,
        },
    }
}


@dataclass
class SSLConfig:
    """SSL/TLS configuration."""
    enabled: bool = True
    cert_dir: str = "~/.hostforge/certs"
    ca_validity_days: int = 3650
    cert_validity_days: int = 365


@dataclass
class LogConfig:
    """Logging configuration."""
    enabled: bool = True
    level: str = "INFO"
    file: Optional[str] = None


@dataclass
class AutoDiscoverConfig:
    """Auto-discovery configuration."""
    enabled: bool = True
    scan_interval: int = 10
    common_ports: List[int] = field(default_factory=lambda: [3000, 3001, 5173, 5174, 8080, 8443, 4173, 4200, 4000, 5000, 9000])


@dataclass
class AccessLogConfig:
    """Access log configuration."""
    enabled: bool = True
    max_entries: int = 1000


@dataclass
class HostForgeConfig:
    """Main HostForge configuration."""
    port: int = 443
    host: str = "0.0.0.0"
    tld: str = "localhost"
    ssl: SSLConfig = field(default_factory=SSLConfig)
    log: LogConfig = field(default_factory=LogConfig)
    auto_discover: AutoDiscoverConfig = field(default_factory=AutoDiscoverConfig)
    access_log: AccessLogConfig = field(default_factory=AccessLogConfig)
    routes: Dict[str, Dict[str, Any]] = field(default_factory=dict)


class ConfigManager:
    """Manages HostForge configuration with hot-reload support."""

    def __init__(self, config_path: Optional[str] = None):
        self._config_path = config_path or self._find_config_file()
        self._config = HostForgeConfig()
        self._last_mtime: float = 0
        self._lock = threading.Lock()
        self._watcher_thread: Optional[threading.Thread] = None
        self._watching = False
        self._on_reload_callbacks: List = []

        if self._config_path:
            self.load()

    @staticmethod
    def _find_config_file() -> Optional[str]:
        """Find config file in standard locations."""
        candidates = [
            "hostforge.yaml",
            "hostforge.yml",
            ".hostforge.yaml",
            ".hostforge.yml",
            os.path.expanduser("~/.hostforge/config.yaml"),
            os.path.expanduser("~/.hostforge/config.yml"),
        ]
        for candidate in candidates:
            if os.path.exists(candidate):
                return candidate
        return None

    def load(self) -> None:
        """Load configuration from YAML file."""
        with self._lock:
            if self._config_path and os.path.exists(self._config_path):
                with open(self._config_path, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}
                self._parse_config(data)
                self._last_mtime = os.path.getmtime(self._config_path)
            else:
                self._parse_config({})

    def _parse_config(self, data: Dict[str, Any]) -> None:
        """Parse raw config dict into HostForgeConfig."""
        hf = data.get("hostforge", {})
        ssl_data = hf.get("ssl", {})
        log_data = hf.get("log", {})
        ad_data = hf.get("auto_discover", {})
        al_data = hf.get("access_log", {})

        self._config = HostForgeConfig(
            port=hf.get("port", 443),
            host=hf.get("host", "0.0.0.0"),
            tld=hf.get("tld", "localhost"),
            ssl=SSLConfig(
                enabled=ssl_data.get("enabled", True),
                cert_dir=os.path.expanduser(ssl_data.get("cert_dir", "~/.hostforge/certs")),
                ca_validity_days=ssl_data.get("ca_validity_days", 3650),
                cert_validity_days=ssl_data.get("cert_validity_days", 365),
            ),
            log=LogConfig(
                enabled=log_data.get("enabled", True),
                level=log_data.get("level", "INFO"),
                file=log_data.get("file"),
            ),
            auto_discover=AutoDiscoverConfig(
                enabled=ad_data.get("enabled", True),
                scan_interval=ad_data.get("scan_interval", 10),
                common_ports=ad_data.get("common_ports", [3000, 3001, 5173, 5174, 8080, 8443, 4173, 4200, 4000, 5000, 9000]),
            ),
            access_log=AccessLogConfig(
                enabled=al_data.get("enabled", True),
                max_entries=al_data.get("max_entries", 1000),
            ),
            routes=data.get("routes", {}),
        )

    @property
    def config(self) -> HostForgeConfig:
        """Get current configuration."""
        with self._lock:
            return self._config

    def check_reload(self) -> bool:
        """Check if config file has changed and reload if needed."""
        if not self._config_path or not os.path.exists(self._config_path):
            return False
        try:
            mtime = os.path.getmtime(self._config_path)
            if mtime > self._last_mtime:
                self.load()
                for cb in self._on_reload_callbacks:
                    try:
                        cb(self._config)
                    except Exception:
                        pass
                return True
        except OSError:
            pass
        return False

    def start_watching(self, interval: float = 2.0) -> None:
        """Start config file watcher thread."""
        if self._watching:
            return
        self._watching = True
        self._watcher_thread = threading.Thread(
            target=self._watch_loop, daemon=True, args=(interval,)
        )
        self._watcher_thread.start()

    def stop_watching(self) -> None:
        """Stop config file watcher."""
        self._watching = False

    def _watch_loop(self, interval: float) -> None:
        """Watch loop for config changes."""
        while self._watching:
            self.check_reload()
            time.sleep(interval)

    def on_reload(self, callback) -> None:
        """Register a callback for config reload events."""
        self._on_reload_callbacks.append(callback)

    def get_route(self, subdomain: str) -> Optional[Dict[str, Any]]:
        """Get route configuration for a subdomain."""
        with self._lock:
            return self._config.routes.get(subdomain)

    def get_all_routes(self) -> Dict[str, Dict[str, Any]]:
        """Get all configured routes."""
        with self._lock:
            return dict(self._config.routes)

    @staticmethod
    def generate_default_config(path: str) -> None:
        """Generate a default config file at the given path."""
        config_content = """# HostForge Configuration
# 轻量级本地开发域名智能路由引擎配置文件

hostforge:
  # Proxy server settings
  port: 443
  host: 0.0.0.0
  tld: localhost

  # SSL/TLS settings
  ssl:
    enabled: true
    cert_dir: "~/.hostforge/certs"
    ca_validity_days: 3650
    cert_validity_days: 365

  # Logging settings
  log:
    enabled: true
    level: INFO
    file: null  # Set to a path to enable file logging

  # Auto-discovery settings
  auto_discover:
    enabled: true
    scan_interval: 10
    common_ports:
      - 3000
      - 3001
      - 5173
      - 5174
      - 8080
      - 8443
      - 4173
      - 4200
      - 4000
      - 5000
      - 9000

  # Access log settings
  access_log:
    enabled: true
    max_entries: 1000

# Route definitions
# Each route maps a subdomain to a local service
routes:
  # Static route examples:
  # myapp:
  #   target: http://localhost:3000
  #   description: "My React application"
  # api:
  #   target: http://localhost:8080
  #   description: "Backend API server"
  # admin:
  #   target: http://localhost:5173
  #   description: "Admin dashboard"
"""
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(config_content)
