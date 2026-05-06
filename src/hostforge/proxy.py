"""
Core reverse proxy engine.
Routes incoming requests to local services based on domain/subdomain.
"""

import http.server
import socketserver
import ssl
import threading
import time
import urllib.request
import urllib.error
import urllib.parse
from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class AccessLogEntry:
    """Represents a single access log entry."""
    timestamp: str
    domain: str
    method: str
    path: str
    status_code: int
    target: str
    response_time_ms: float
    client_ip: str


class AccessLogger:
    """Manages access logs with a circular buffer."""

    def __init__(self, max_entries: int = 1000):
        self._max_entries = max_entries
        self._entries: List[AccessLogEntry] = []
        self._lock = threading.Lock()

    def log(self, entry: AccessLogEntry) -> None:
        """Add a new log entry."""
        with self._lock:
            self._entries.append(entry)
            if len(self._entries) > self._max_entries:
                self._entries = self._entries[-self._max_entries:]

    def get_entries(self, limit: int = 50) -> List[AccessLogEntry]:
        """Get recent log entries."""
        with self._lock:
            return list(self._entries[-limit:])

    def clear(self) -> None:
        """Clear all entries."""
        with self._lock:
            self._entries.clear()

    def format_entry(self, entry: AccessLogEntry) -> str:
        """Format a log entry for display."""
        status_color = "\033[32m" if entry.status_code < 400 else "\033[31m"
        reset = "\033[0m"
        return (
            f"{entry.timestamp} | {entry.client_ip} | "
            f"{entry.method} {entry.domain}{entry.path} -> {entry.target} | "
            f"{status_color}{entry.status_code}{reset} | "
            f"{entry.response_time_ms:.1f}ms"
        )


class ProxyHandler(http.server.BaseHTTPRequestHandler):
    """HTTP request handler that proxies requests to local services."""

    # Class-level registry set by ProxyServer
    route_map: Dict[str, str] = {}
    default_target: Optional[str] = None
    tld: str = "localhost"
    access_logger: Optional[AccessLogger] = None
    discovery_routes: Dict[str, str] = {}

    def log_message(self, format, *args):
        """Override to suppress default logging."""
        pass

    def _get_target(self) -> Optional[str]:
        """Determine the target URL based on the Host header."""
        host = self.headers.get("Host", "")
        # Remove port from host
        hostname = host.split(":")[0].lower()

        # Check static routes first
        if hostname in self.route_map:
            return self.route_map[hostname]

        # Check discovery routes
        if hostname in self.discovery_routes:
            return self.discovery_routes[hostname]

        # Check if it's a subdomain of our TLD
        if hostname.endswith(f".{self.tld}"):
            subdomain = hostname[: -(len(self.tld) + 1)]
            if subdomain in self.route_map:
                return self.route_map[subdomain]
            if subdomain in self.discovery_routes:
                return self.discovery_routes[subdomain]

        return self.default_target

    def _proxy_request(self) -> None:
        """Proxy the request to the target."""
        target = self._get_target()
        start_time = time.time()

        if not target:
            self._send_error_response(404, f"No route configured for host: {self.headers.get('Host', 'unknown')}", start_time)
            return

        try:
            # Build target URL
            target_url = target.rstrip("/")
            target_url += self.path

            # Build headers
            headers = {}
            for key, value in self.headers.items():
                if key.lower() not in ("host", "connection", "transfer-encoding"):
                    headers[key] = value

            # Set proper Host header for target
            parsed_target = urllib.parse.urlparse(target)
            headers["Host"] = parsed_target.netloc

            # Read request body if present
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length) if content_length > 0 else None

            # Create proxy request
            req = urllib.request.Request(target_url, data=body, headers=headers, method=self.command)

            # Execute request
            try:
                response = urllib.request.urlopen(req, timeout=30)
                status_code = response.getcode()
                response_headers = dict(response.headers)
                response_body = response.read()
            except urllib.error.HTTPError as e:
                status_code = e.code
                response_headers = dict(e.headers)
                response_body = e.read()

            # Send response
            self.send_response(status_code)

            # Forward response headers
            skip_headers = {"transfer-encoding", "connection", "keep-alive"}
            for key, value in response_headers.items():
                if key.lower() not in skip_headers:
                    self.send_header(key, value)

            if response_body:
                self.send_header("Content-Length", str(len(response_body)))
            self.end_headers()

            if response_body:
                self.wfile.write(response_body)

            # Log access
            self._log_access(status_code, target, start_time)

        except urllib.error.URLError as e:
            self._send_error_response(502, f"Bad Gateway: Cannot connect to {target} - {e.reason}", start_time)
        except Exception as e:
            self._send_error_response(500, f"Internal Server Error: {str(e)}", start_time)

    def _send_error_response(self, code: int, message: str, start_time: float) -> None:
        """Send an error response."""
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        error_html = f"""<!DOCTYPE html>
<html><head><title>HostForge - Error {code}</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; 
       display: flex; justify-content: center; align-items: center; 
       min-height: 100vh; margin: 0; background: #1a1a2e; color: #e0e0e0; }}
.container {{ text-align: center; padding: 40px; }}
.code {{ font-size: 72px; font-weight: bold; color: #e94560; margin: 0; }}
.message {{ font-size: 18px; color: #a0a0b0; margin-top: 16px; }}
.hint {{ font-size: 14px; color: #606080; margin-top: 24px; }}
</style></head>
<body><div class="container">
<div class="code">{code}</div>
<div class="message">{message}</div>
<div class="hint">HostForge - Local Development Domain Router</div>
</div></body></html>"""
        self.send_header("Content-Length", str(len(error_html)))
        self.end_headers()
        self.wfile.write(error_html.encode("utf-8"))
        self._log_access(code, "error", start_time)

    def _log_access(self, status_code: int, target: str, start_time: float) -> None:
        """Log the access."""
        if self.access_logger:
            elapsed = (time.time() - start_time) * 1000
            entry = AccessLogEntry(
                timestamp=datetime.now().strftime("%H:%M:%S"),
                domain=self.headers.get("Host", "unknown"),
                method=self.command,
                path=self.path,
                status_code=status_code,
                target=target,
                response_time_ms=elapsed,
                client_ip=self.client_address[0],
            )
            self.access_logger.log(entry)

    # Handle all HTTP methods
    do_GET = _proxy_request
    do_POST = _proxy_request
    do_PUT = _proxy_request
    do_DELETE = _proxy_request
    do_PATCH = _proxy_request
    do_HEAD = _proxy_request
    do_OPTIONS = _proxy_request


class ProxyServer:
    """Core reverse proxy server with domain-based routing."""

    def __init__(self, host: str = "0.0.0.0", port: int = 443, tld: str = "localhost"):
        self._host = host
        self._port = port
        self._tld = tld
        self._server: Optional[socketserver.TCPServer] = None
        self._access_logger = AccessLogger()
        self._static_routes: Dict[str, str] = {}
        self._discovery_routes: Dict[str, str] = {}

    def add_route(self, subdomain: str, target: str) -> None:
        """Add a static route mapping."""
        self._static_routes[subdomain.lower()] = target
        self._update_handler_routes()

    def remove_route(self, subdomain: str) -> None:
        """Remove a static route mapping."""
        self._static_routes.pop(subdomain.lower(), None)
        self._update_handler_routes()

    def set_discovery_routes(self, routes: Dict[str, str]) -> None:
        """Set discovery-based routes."""
        self._discovery_routes = routes
        self._update_handler_routes()

    def set_default_target(self, target: str) -> None:
        """Set the default target for unmatched routes."""
        ProxyHandler.default_target = target

    def _update_handler_routes(self) -> None:
        """Update the handler's route map."""
        ProxyHandler.route_map = dict(self._static_routes)
        ProxyHandler.discovery_routes = dict(self._discovery_routes)
        ProxyHandler.tld = self._tld
        ProxyHandler.access_logger = self._access_logger

    def start(self, ssl_context: Optional[ssl.SSLContext] = None) -> None:
        """Start the proxy server."""
        self._update_handler_routes()

        class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
            daemon_threads = True
            allow_reuse_address = True

        try:
            self._server = ThreadedHTTPServer((self._host, self._port), ProxyHandler)
            if ssl_context:
                self._server.socket = ssl_context.wrap_socket(
                    self._server.socket, server_side=True
                )
        except OSError as e:
            raise RuntimeError(f"Failed to start server on {self._host}:{self._port}: {e}")

        server_thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        server_thread.start()

    def stop(self) -> None:
        """Stop the proxy server."""
        if self._server:
            self._server.shutdown()

    @property
    def access_logger(self) -> AccessLogger:
        return self._access_logger

    @property
    def is_running(self) -> bool:
        return self._server is not None
