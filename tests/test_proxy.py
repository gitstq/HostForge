"""Tests for HostForge proxy module."""

import threading
import time
import pytest
from hostforge.proxy import ProxyServer, ProxyHandler, AccessLogger, AccessLogEntry


class TestAccessLogger:
    """Test AccessLogger functionality."""

    def test_log_and_retrieve(self):
        """Test logging and retrieving entries."""
        logger = AccessLogger(max_entries=10)

        entry = AccessLogEntry(
            timestamp="12:00:00",
            domain="myapp.localhost",
            method="GET",
            path="/api/test",
            status_code=200,
            target="http://localhost:3000",
            response_time_ms=15.5,
            client_ip="127.0.0.1",
        )
        logger.log(entry)

        entries = logger.get_entries()
        assert len(entries) == 1
        assert entries[0].domain == "myapp.localhost"
        assert entries[0].status_code == 200

    def test_max_entries(self):
        """Test circular buffer behavior."""
        logger = AccessLogger(max_entries=5)

        for i in range(10):
            entry = AccessLogEntry(
                timestamp=f"12:00:0{i}",
                domain=f"app{i}.localhost",
                method="GET",
                path="/",
                status_code=200,
                target="http://localhost:3000",
                response_time_ms=10.0,
                client_ip="127.0.0.1",
            )
            logger.log(entry)

        entries = logger.get_entries()
        assert len(entries) == 5
        assert entries[0].domain == "app5.localhost"

    def test_clear(self):
        """Test clearing entries."""
        logger = AccessLogger()
        entry = AccessLogEntry(
            timestamp="12:00:00",
            domain="test.localhost",
            method="GET",
            path="/",
            status_code=200,
            target="http://localhost:3000",
            response_time_ms=5.0,
            client_ip="127.0.0.1",
        )
        logger.log(entry)
        assert len(logger.get_entries()) == 1

        logger.clear()
        assert len(logger.get_entries()) == 0

    def test_format_entry(self):
        """Test entry formatting."""
        logger = AccessLogger()
        entry = AccessLogEntry(
            timestamp="12:00:00",
            domain="test.localhost",
            method="GET",
            path="/",
            status_code=200,
            target="http://localhost:3000",
            response_time_ms=15.5,
            client_ip="127.0.0.1",
        )
        formatted = logger.format_entry(entry)
        assert "GET" in formatted
        assert "200" in formatted
        assert "15.5ms" in formatted


class TestProxyServer:
    """Test ProxyServer functionality."""

    def test_add_and_remove_route(self):
        """Test route management."""
        server = ProxyServer(port=18443)
        server.add_route("myapp", "http://localhost:3000")
        server.add_route("api", "http://localhost:8080")

        assert "myapp" in ProxyHandler.route_map
        assert "api" in ProxyHandler.route_map
        assert ProxyHandler.route_map["myapp"] == "http://localhost:3000"

        server.remove_route("myapp")
        assert "myapp" not in ProxyHandler.route_map
        assert "api" in ProxyHandler.route_map

    def test_set_discovery_routes(self):
        """Test discovery route management."""
        server = ProxyServer(port=18443)
        server.set_discovery_routes({
            "vite": "http://localhost:5173",
            "next": "http://localhost:3000",
        })

        assert "vite" in ProxyHandler.discovery_routes
        assert ProxyHandler.discovery_routes["vite"] == "http://localhost:5173"

    def test_set_default_target(self):
        """Test default target setting."""
        server = ProxyServer(port=18443)
        server.set_default_target("http://localhost:3000")
        assert ProxyHandler.default_target == "http://localhost:3000"

    def test_server_not_running_initially(self):
        """Test server state before start."""
        server = ProxyServer(port=18443)
        assert not server.is_running

    def test_access_logger_property(self):
        """Test access logger property."""
        server = ProxyServer(port=18443)
        assert server.access_logger is not None
        assert isinstance(server.access_logger, AccessLogger)


class TestRouteResolution:
    """Test route resolution logic."""

    def _resolve_target(self, host_header, route_map=None, discovery_routes=None, default_target=None, tld="localhost"):
        """Helper to test route resolution logic directly."""
        route_map = route_map or {}
        discovery_routes = discovery_routes or {}
        host = host_header.split(":")[0].lower()

        if host in route_map:
            return route_map[host]
        if host in discovery_routes:
            return discovery_routes[host]
        if host.endswith(f".{tld}"):
            subdomain = host[: -(len(tld) + 1)]
            if subdomain in route_map:
                return route_map[subdomain]
            if subdomain in discovery_routes:
                return discovery_routes[subdomain]
        return default_target

    def test_route_resolution_subdomain(self):
        """Test subdomain-based route resolution."""
        target = self._resolve_target(
            "myapp.localhost",
            route_map={"myapp": "http://localhost:3000"},
        )
        assert target == "http://localhost:3000"

    def test_route_resolution_discovery(self):
        """Test discovery-based route resolution."""
        target = self._resolve_target(
            "vite.localhost",
            discovery_routes={"vite": "http://localhost:5173"},
        )
        assert target == "http://localhost:5173"

    def test_route_resolution_no_match(self):
        """Test no matching route."""
        target = self._resolve_target("unknown.localhost")
        assert target is None

    def test_route_resolution_with_port(self):
        """Test route resolution with port in host header."""
        target = self._resolve_target(
            "myapp.localhost:8443",
            route_map={"myapp": "http://localhost:3000"},
        )
        assert target == "http://localhost:3000"

    def test_route_resolution_default_target(self):
        """Test default target fallback."""
        target = self._resolve_target(
            "unknown.localhost",
            default_target="http://localhost:3000",
        )
        assert target == "http://localhost:3000"

    def test_route_resolution_case_insensitive(self):
        """Test case-insensitive host matching."""
        target = self._resolve_target(
            "MyApp.LocalHost",
            route_map={"myapp": "http://localhost:3000"},
        )
        assert target == "http://localhost:3000"

    def test_route_resolution_custom_tld(self):
        """Test custom TLD."""
        target = self._resolve_target(
            "myapp.test",
            route_map={"myapp": "http://localhost:3000"},
            tld="test",
        )
        assert target == "http://localhost:3000"
