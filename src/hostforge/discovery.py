"""
Service auto-discovery module.
Detects running local dev servers and auto-registers domain routes.
"""

import socket
import threading
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class DiscoveredService:
    """Represents a discovered local service."""
    port: int
    name: str
    protocol: str
    detected_at: float
    response_headers: Dict[str, str] = field(default_factory=dict)
    subdomain: Optional[str] = None


class ServiceDiscovery:
    """Auto-discovers local development servers."""

    # Common server signatures for identification
    SERVER_SIGNATURES = {
        "vite": ["vite", "x-vite"],
        "webpack": ["webpack"],
        "next": ["next", "x-nextjs"],
        "nuxt": ["nuxt", "x-nuxt"],
        "react": ["react"],
        "express": ["express", "x-powered-by: express"],
        "django": ["django", "server: wagtail"],
        "flask": ["flask", "werkzeug"],
        "fastapi": ["fastapi", "uvicorn"],
        "rails": ["rails", "x-rack"],
        "laravel": ["laravel"],
        "spring": ["spring", "x-application-context"],
        "angular": ["angular"],
        "svelte": ["svelte"],
        "astro": ["astro"],
        "remix": ["remix"],
        "gatsby": ["gatsby"],
        "vue": ["vue", "nuxt"],
        "aspnet": ["asp.net", "x-aspnet"],
        "go": ["go-http"],
        "rust": ["actix", "axum", "rocket", "warp"],
    }

    def __init__(self, common_ports: Optional[List[int]] = None, scan_interval: int = 10):
        self._common_ports = common_ports or [
            3000, 3001, 5173, 5174, 8080, 8443, 4173, 4200, 4000, 5000, 9000
        ]
        self._scan_interval = scan_interval
        self._discovered: Dict[int, DiscoveredService] = {}
        self._lock = threading.Lock()
        self._scanner_thread: Optional[threading.Thread] = None
        self._scanning = False
        self._on_discover_callbacks: List = []
        self._on_remove_callbacks: List = []

    def scan(self) -> Dict[int, DiscoveredService]:
        """Perform a single scan of common ports."""
        current_services: Dict[int, DiscoveredService] = {}

        for port in self._common_ports:
            service = self._probe_port(port)
            if service:
                current_services[port] = service

        with self._lock:
            # Detect new services
            for port, service in current_services.items():
                if port not in self._discovered:
                    for cb in self._on_discover_callbacks:
                        try:
                            cb(service)
                        except Exception:
                            pass

            # Detect removed services
            for port in list(self._discovered.keys()):
                if port not in current_services:
                    for cb in self._on_remove_callbacks:
                        try:
                            cb(self._discovered[port])
                        except Exception:
                            pass

            self._discovered = current_services

        return current_services

    def _probe_port(self, port: int) -> Optional[DiscoveredService]:
        """Probe a single port to detect running service."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1.0)
            result = sock.connect_ex(("127.0.0.1", port))
            if result != 0:
                sock.close()
                return None

            # Try to send an HTTP request and read response headers
            try:
                sock.sendall(
                    b"GET / HTTP/1.1\r\n"
                    b"Host: localhost\r\n"
                    b"Connection: close\r\n\r\n"
                )
                response = b""
                sock.settimeout(2.0)
                while True:
                    chunk = sock.recv(4096)
                    if not chunk:
                        break
                    response += chunk
                    if b"\r\n\r\n" in response:
                        break
            except (socket.timeout, OSError):
                response = b""
            finally:
                sock.close()

            # Parse response headers
            headers = self._parse_headers(response)
            server_type = self._identify_server(headers, response)

            return DiscoveredService(
                port=port,
                name=server_type or f"service-{port}",
                protocol="http",
                detected_at=time.time(),
                response_headers=headers,
                subdomain=self._generate_subdomain(server_type, port),
            )

        except (socket.error, OSError):
            return None

    def _parse_headers(self, response: bytes) -> Dict[str, str]:
        """Parse HTTP response headers."""
        headers = {}
        try:
            header_section = response.split(b"\r\n\r\n")[0].decode("utf-8", errors="ignore")
            lines = header_section.split("\r\n")
            for line in lines[1:]:  # Skip status line
                if ":" in line:
                    key, value = line.split(":", 1)
                    headers[key.strip().lower()] = value.strip()
        except (IndexError, UnicodeDecodeError):
            pass
        return headers

    def _identify_server(self, headers: Dict[str, str], response: bytes) -> Optional[str]:
        """Identify the server type from headers and response body."""
        response_text = response.decode("utf-8", errors="ignore").lower()
        headers_text = "\n".join(f"{k}: {v}" for k, v in headers.items()).lower()

        combined = headers_text + "\n" + response_text

        for server_name, signatures in self.SERVER_SIGNATURES.items():
            for sig in signatures:
                if sig.lower() in combined:
                    return server_name

        # Check server header
        server_header = headers.get("server", "").lower()
        if server_header:
            return server_header.split("/")[0].strip()

        return None

    def _generate_subdomain(self, server_type: Optional[str], port: int) -> str:
        """Generate a subdomain for the discovered service."""
        if server_type:
            # Clean up server type for use as subdomain
            clean = server_type.lower().replace(" ", "").replace("/", "-")
            # Remove version numbers
            clean = "".join(c for c in clean if c.isalnum() or c == "-")
            return clean[:20] if clean else f"port-{port}"
        return f"port-{port}"

    def get_discovered(self) -> Dict[int, DiscoveredService]:
        """Get all currently discovered services."""
        with self._lock:
            return dict(self._discovered)

    def start_scanning(self) -> None:
        """Start the background scanning loop."""
        if self._scanning:
            return
        self._scanning = True
        self._scanner_thread = threading.Thread(target=self._scan_loop, daemon=True)
        self._scanner_thread.start()

    def stop_scanning(self) -> None:
        """Stop the background scanning loop."""
        self._scanning = False

    def _scan_loop(self) -> None:
        """Background scan loop."""
        while self._scanning:
            self.scan()
            time.sleep(self._scan_interval)

    def on_discover(self, callback) -> None:
        """Register callback for new service discovery."""
        self._on_discover_callbacks.append(callback)

    def on_remove(self, callback) -> None:
        """Register callback for service removal."""
        self._on_remove_callbacks.append(callback)
