"""Tests for HostForge service discovery module."""

import socket
import threading
import time
import pytest
from hostforge.discovery import ServiceDiscovery, DiscoveredService


class TestServiceDiscovery:
    """Test ServiceDiscovery functionality."""

    def test_init_default_ports(self):
        """Test default port list."""
        discovery = ServiceDiscovery()
        assert 3000 in discovery._common_ports
        assert 5173 in discovery._common_ports
        assert 8080 in discovery._common_ports

    def test_init_custom_ports(self):
        """Test custom port list."""
        discovery = ServiceDiscovery(common_ports=[9999, 8888])
        assert 9999 in discovery._common_ports
        assert 8888 in discovery._common_ports
        assert 3000 not in discovery._common_ports

    def test_probe_open_port(self):
        """Test probing an actually open port."""
        # Start a simple TCP server
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind(("127.0.0.1", 0))
        server_socket.listen(1)
        port = server_socket.getsockname()[1]

        discovery = ServiceDiscovery(common_ports=[port])
        service = discovery._probe_port(port)

        server_socket.close()

        assert service is not None
        assert service.port == port

    def test_probe_closed_port(self):
        """Test probing a closed port."""
        discovery = ServiceDiscovery(common_ports=[59999])
        service = discovery._probe_port(59999)
        assert service is None

    def test_identify_server(self):
        """Test server type identification."""
        discovery = ServiceDiscovery()

        # Test Vite identification
        headers = {"server": "vite"}
        assert discovery._identify_server(headers, b"") == "vite"

        # Test Next.js identification
        headers = {"x-nextjs": "1"}
        assert discovery._identify_server(headers, b"") == "next"

        # Test unknown server
        headers = {"server": "unknown-custom-server/1.0"}
        result = discovery._identify_server(headers, b"")
        assert result == "unknown-custom-server"

    def test_generate_subdomain(self):
        """Test subdomain generation."""
        discovery = ServiceDiscovery()

        assert discovery._generate_subdomain("vite", 3000) == "vite"
        assert discovery._generate_subdomain("next", 5173) == "next"
        assert discovery._generate_subdomain(None, 9999) == "port-9999"

    def test_discovered_service_dataclass(self):
        """Test DiscoveredService dataclass."""
        service = DiscoveredService(
            port=3000,
            name="vite",
            protocol="http",
            detected_at=time.time(),
            subdomain="vite",
        )
        assert service.port == 3000
        assert service.name == "vite"
        assert service.subdomain == "vite"


class TestDiscoveredService:
    """Test DiscoveredService dataclass."""

    def test_creation(self):
        """Test service creation with all fields."""
        service = DiscoveredService(
            port=8080,
            name="express",
            protocol="http",
            detected_at=1234567890.0,
            response_headers={"server": "express"},
            subdomain="express",
        )
        assert service.port == 8080
        assert service.response_headers["server"] == "express"
