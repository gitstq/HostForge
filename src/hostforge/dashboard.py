"""
Terminal UI dashboard for HostForge.
Displays active routes, access logs, and system status.
"""

import threading
import time
import os
import sys
from typing import Dict, Optional, List, TYPE_CHECKING

if TYPE_CHECKING:
    from .proxy import ProxyServer, AccessLogger
    from .discovery import ServiceDiscovery


class Dashboard:
    """Terminal dashboard for monitoring HostForge."""

    def __init__(self, proxy_server: "ProxyServer", discovery: Optional["ServiceDiscovery"] = None):
        self._proxy = proxy_server
        self._discovery = discovery
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._last_log_count = 0

    def start(self) -> None:
        """Start the dashboard display loop."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._display_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop the dashboard."""
        self._running = False

    def _clear_screen(self) -> None:
        """Clear the terminal screen."""
        os.system("clear" if os.name != "nt" else "cls")

    def _display_loop(self) -> None:
        """Main display loop."""
        while self._running:
            self._render()
            time.sleep(2)

    def _render(self) -> None:
        """Render the dashboard."""
        self._clear_screen()

        lines = []
        lines.append("╔══════════════════════════════════════════════════════════════════════╗")
        lines.append("║                    ⚡ HostForge Dashboard ⚡                      ║")
        lines.append("║          Lightweight Local Dev Domain Router                     ║")
        lines.append("╠══════════════════════════════════════════════════════════════════════╣")

        # Routes section
        lines.append("║ 📍 Active Routes                                                    ║")
        lines.append("║──────────────────────────────────────────────────────────────────────║")

        routes = self._get_all_routes()
        if routes:
            for subdomain, target in routes.items():
                line = f"║   {subdomain}.localhost → {target}"
                line = line[:66].ljust(66) + "║"
                lines.append(line)
        else:
            lines.append("║   No active routes configured                                       ║")

        # Discovered services
        if self._discovery:
            discovered = self._discovery.get_discovered()
            if discovered:
                lines.append("║──────────────────────────────────────────────────────────────────────║")
                lines.append("║ 🔍 Discovered Services                                              ║")
                lines.append("║──────────────────────────────────────────────────────────────────────║")
                for port, service in discovered.items():
                    subdomain = service.subdomain or f"port-{port}"
                    line = f"║   :{port} → {subdomain}.localhost ({service.name})"
                    line = line[:66].ljust(66) + "║"
                    lines.append(line)

        # Access logs
        lines.append("║──────────────────────────────────────────────────────────────────────║")
        lines.append("║ 📊 Recent Access Logs                                                ║")
        lines.append("║──────────────────────────────────────────────────────────────────────║")

        log_entries = self._proxy.access_logger.get_entries(limit=8)
        if log_entries:
            for entry in log_entries:
                status_icon = "✅" if entry.status_code < 400 else "❌"
                line = f"║   {status_icon} {entry.method:4s} {entry.domain}{entry.path[:20]:20s} → {entry.status_code} ({entry.response_time_ms:.0f}ms)"
                line = line[:66].ljust(66) + "║"
                lines.append(line)
        else:
            lines.append("║   No requests yet                                                    ║")

        # Footer
        lines.append("╠══════════════════════════════════════════════════════════════════════╣")
        lines.append("║  Press Ctrl+C to stop HostForge                                      ║")
        lines.append("╚══════════════════════════════════════════════════════════════════════╝")

        output = "\n".join(lines)
        try:
            print(output, flush=True)
        except (BrokenPipeError, OSError):
            pass

    def _get_all_routes(self) -> Dict[str, str]:
        """Get all active routes (static + discovery)."""
        routes = {}
        # Static routes from handler
        from .proxy import ProxyHandler
        routes.update(ProxyHandler.route_map)
        routes.update(ProxyHandler.discovery_routes)
        return routes
