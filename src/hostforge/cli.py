"""
HostForge CLI - Main entry point.
轻量级本地开发域名智能路由引擎命令行工具
"""

import argparse
import os
import signal
import sys
import threading

# Add src to path for development
src_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from hostforge.config import ConfigManager
from hostforge.cert_manager import CertificateManager
from hostforge.discovery import ServiceDiscovery
from hostforge.proxy import ProxyServer
from hostforge.dashboard import Dashboard
from hostforge import __version__


def cmd_init(args):
    """Initialize HostForge with default configuration."""
    config_path = args.config or "hostforge.yaml"
    if os.path.exists(config_path):
        print(f"⚠️  Configuration file already exists: {config_path}")
        overwrite = input("   Overwrite? [y/N]: ").strip().lower()
        if overwrite != "y":
            print("   Aborted.")
            return

    ConfigManager.generate_default_config(config_path)
    print(f"✅ Configuration file created: {config_path}")
    print(f"   Edit the file to add your routes, then run: hostforge start")


def cmd_start(args):
    """Start the HostForge proxy server."""
    config_path = args.config if hasattr(args, "config") and args.config else None
    no_ssl = args.no_ssl if hasattr(args, "no_ssl") else False
    port = args.port if hasattr(args, "port") and args.port else None

    # Load configuration
    config_mgr = ConfigManager(config_path)
    config = config_mgr.config

    # Override port if specified
    if port:
        config.port = port

    print(f"""
╔══════════════════════════════════════════════════════════════╗
║                    ⚡ HostForge v{__version__} ⚡                      ║
║       Lightweight Local Dev Domain Routing Engine            ║
╚══════════════════════════════════════════════════════════════╝
""")

    # Setup SSL
    ssl_context = None
    if config.ssl.enabled and not no_ssl:
        print("🔒 Setting up SSL/TLS...")
        cert_mgr = CertificateManager(
            cert_dir=config.ssl.cert_dir,
            ca_validity_days=config.ssl.ca_validity_days,
            cert_validity_days=config.ssl.cert_validity_days,
        )
        cert_mgr.ensure_ca()
        ssl_context = cert_mgr.get_ssl_context(f"*.{config.tld}")
        print(f"   CA Certificate: {cert_mgr.ca_cert_path}")

        # Check if CA is already trusted
        if not _is_ca_trusted(cert_mgr.ca_cert_path):
            print()
            print("⚠️  CA certificate is not yet trusted by your system.")
            print("   Install it to avoid browser security warnings:")
            print(cert_mgr.install_ca_instructions())

    # Create proxy server
    proxy = ProxyServer(host=config.host, port=config.port, tld=config.tld)

    # Load static routes
    routes = config_mgr.get_all_routes()
    for subdomain, route_config in routes.items():
        target = route_config.get("target", f"http://localhost:{route_config.get('port', 3000)}")
        proxy.add_route(subdomain, target)
        desc = route_config.get("description", "")
        print(f"📍 Route: {subdomain}.{config.tld} → {target} {f'({desc})' if desc else ''}")

    # Setup auto-discovery
    discovery = None
    if config.auto_discover.enabled:
        print(f"🔍 Auto-discovery enabled (scanning every {config.auto_discover.scan_interval}s)...")
        discovery = ServiceDiscovery(
            common_ports=config.auto_discover.common_ports,
            scan_interval=config.auto_discover.scan_interval,
        )

        def on_service_discovered(service):
            target = f"http://localhost:{service.port}"
            proxy.set_discovery_routes({
                s.subdomain: f"http://localhost:{s.port}"
                for s in discovery.get_discovered().values()
                if s.subdomain
            })
            print(f"   🔎 Discovered: {service.name} on :{service.port} → {service.subdomain}.{config.tld}")

        discovery.on_discover(on_service_discovered)
        discovery.start_scanning()

    # Setup config hot-reload
    def on_config_reload(new_config):
        routes = config_mgr.get_all_routes()
        for subdomain, route_config in routes.items():
            target = route_config.get("target", f"http://localhost:{route_config.get('port', 3000)}")
            proxy.add_route(subdomain, target)
        print("   🔄 Configuration reloaded")

    config_mgr.on_reload(on_config_reload)
    config_mgr.start_watching()

    # Start proxy
    protocol = "https" if ssl_context else "http"
    print(f"\n🚀 Starting {protocol} proxy on {config.host}:{config.port}...")
    try:
        proxy.start(ssl_context)
    except RuntimeError as e:
        print(f"❌ Failed to start server: {e}")
        if config.port <= 1024:
            print("   Hint: Ports below 1024 require root/admin privileges.")
            print(f"   Try: hostforge start --port 8443")
        sys.exit(1)

    print(f"✅ HostForge is running!")
    print(f"   Access your services at: https://<subdomain>.localhost:{config.port}")
    if routes:
        print(f"\n   Configured routes:")
        for subdomain in routes:
            print(f"     • https://{subdomain}.{config.tld}:{config.port}")

    # Start dashboard
    dashboard = Dashboard(proxy, discovery)
    dashboard.start()

    # Graceful shutdown
    def shutdown(signum, frame):
        print("\n\n🛑 Shutting down HostForge...")
        dashboard.stop()
        if discovery:
            discovery.stop_scanning()
        config_mgr.stop_watching()
        proxy.stop()
        print("✅ HostForge stopped. Goodbye!")
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    # Keep main thread alive
    try:
        while True:
            signal.pause()
    except (AttributeError, KeyboardInterrupt):
        pass


def cmd_routes(args):
    """List all configured routes."""
    config_path = args.config if hasattr(args, "config") and args.config else None
    config_mgr = ConfigManager(config_path)
    routes = config_mgr.get_all_routes()

    if not routes:
        print("📭 No routes configured.")
        print("   Add routes to your hostforge.yaml file:")
        print("   routes:")
        print("     myapp:")
        print("       target: http://localhost:3000")
        return

    print(f"\n📍 Configured Routes ({len(routes)}):\n")
    for subdomain, route_config in routes.items():
        target = route_config.get("target", f"http://localhost:{route_config.get('port', 3000)}")
        desc = route_config.get("description", "")
        print(f"   {subdomain}.localhost → {target}")
        if desc:
            print(f"   └─ {desc}")


def cmd_ca(args):
    """Manage CA certificates."""
    action = args.action
    config_path = args.config if hasattr(args, "config") and args.config else None
    config_mgr = ConfigManager(config_path)
    config = config_mgr.config

    cert_mgr = CertificateManager(
        cert_dir=config.ssl.cert_dir,
        ca_validity_days=config.ssl.ca_validity_days,
        cert_validity_days=config.ssl.cert_validity_days,
    )

    if action == "install":
        cert_mgr.ensure_ca()
        print(cert_mgr.install_ca_instructions())
    elif action == "create":
        cert_mgr.ensure_ca()
        print(f"✅ CA certificate created: {cert_mgr.ca_cert_path}")
        print(f"   Key: {cert_mgr.ca_key_path}")
    elif action == "info":
        if cert_mgr.ca_exists:
            print(f"✅ CA certificate exists: {cert_mgr.ca_cert_path}")
        else:
            print("❌ CA certificate not found. Run: hostforge ca create")


def _is_ca_trusted(ca_path: str) -> bool:
    """Check if the CA certificate is trusted by the system."""
    import subprocess
    try:
        if sys.platform == "darwin":
            result = subprocess.run(
                ["security", "find-certificate", "-a", "-c", "HostForge Local CA", "/Library/Keychains/System.keychain"],
                capture_output=True, text=True
            )
            return result.returncode == 0
        elif sys.platform == "win32":
            result = subprocess.run(
                ["certutil", "-store", "Root"],
                capture_output=True, text=True
            )
            return "HostForge" in result.stdout
        else:
            result = subprocess.run(
                ["trust", "list"],
                capture_output=True, text=True
            )
            return "HostForge" in result.stdout
    except (FileNotFoundError, subprocess.SubprocessError):
        return False


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="hostforge",
        description="⚡ HostForge - Lightweight Local Development Domain Intelligent Routing Engine",
        epilog="轻量级本地开发域名智能路由引擎 | Zero dependencies, pure Python",
    )
    parser.add_argument("-v", "--version", action="version", version=f"HostForge v{__version__}")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # init command
    init_parser = subparsers.add_parser("init", help="Initialize HostForge with default config")
    init_parser.add_argument("-c", "--config", help="Config file path", default="hostforge.yaml")

    # start command
    start_parser = subparsers.add_parser("start", help="Start the HostForge proxy server")
    start_parser.add_argument("-c", "--config", help="Config file path")
    start_parser.add_argument("-p", "--port", type=int, help="Override proxy port")
    start_parser.add_argument("--no-ssl", action="store_true", help="Disable SSL/TLS")

    # routes command
    routes_parser = subparsers.add_parser("routes", help="List configured routes")
    routes_parser.add_argument("-c", "--config", help="Config file path")

    # ca command
    ca_parser = subparsers.add_parser("ca", help="Manage CA certificates")
    ca_parser.add_argument("action", choices=["create", "install", "info"], help="CA action")
    ca_parser.add_argument("-c", "--config", help="Config file path")

    args = parser.parse_args()

    if args.command == "init":
        cmd_init(args)
    elif args.command == "start":
        cmd_start(args)
    elif args.command == "routes":
        cmd_routes(args)
    elif args.command == "ca":
        cmd_ca(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
