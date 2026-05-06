"""
SSL/TLS certificate management module.
Handles local CA creation and domain certificate generation.
"""

import os
import ssl
import hashlib
import ipaddress
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional, Tuple

# Try to import cryptography for cert generation
try:
    from cryptography import x509
    from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.backends import default_backend
    HAS_CRYPTOGRAPHY = True
except ImportError:
    HAS_CRYPTOGRAPHY = False


class CertificateManager:
    """Manages local SSL/TLS certificates for .localhost domains."""

    def __init__(self, cert_dir: str, ca_validity_days: int = 3650, cert_validity_days: int = 365):
        self._cert_dir = os.path.expanduser(cert_dir)
        self._ca_validity_days = ca_validity_days
        self._cert_validity_days = cert_validity_days
        self._ensure_cert_dir()

    def _ensure_cert_dir(self) -> None:
        """Ensure certificate directory exists."""
        os.makedirs(self._cert_dir, exist_ok=True)

    @property
    def ca_cert_path(self) -> str:
        return os.path.join(self._cert_dir, "hostforge-ca.crt")

    @property
    def ca_key_path(self) -> str:
        return os.path.join(self._cert_dir, "hostforge-ca.key")

    @property
    def ca_exists(self) -> bool:
        return os.path.exists(self.ca_cert_path) and os.path.exists(self.ca_key_path)

    def ensure_ca(self) -> Tuple[str, str]:
        """Ensure CA certificate exists, create if needed."""
        if not self.ca_exists:
            self._create_ca()
        return self.ca_cert_path, self.ca_key_path

    def _create_ca(self) -> None:
        """Create a self-signed CA certificate."""
        if not HAS_CRYPTOGRAPHY:
            self._create_ca_fallback()
            return

        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
            backend=default_backend(),
        )

        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, "CN"),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Local"),
            x509.NameAttribute(NameOID.LOCALITY_NAME, "Local"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "HostForge Local CA"),
            x509.NameAttribute(NameOID.COMMON_NAME, "HostForge Local CA"),
        ])

        now = datetime.now(timezone.utc)
        cert = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(issuer)
            .public_key(private_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now)
            .not_valid_after(now + timedelta(days=self._ca_validity_days))
            .add_extension(
                x509.BasicConstraints(ca=True, path_length=None),
                critical=True,
            )
            .add_extension(
                x509.KeyUsage(
                    digital_signature=True,
                    key_cert_sign=True,
                    crl_sign=True,
                    content_commitment=False,
                    key_encipherment=False,
                    data_encipherment=False,
                    key_agreement=False,
                    encipher_only=False,
                    decipher_only=False,
                ),
                critical=True,
            )
            .add_extension(
                x509.SubjectKeyIdentifier.from_public_key(private_key.public_key()),
                critical=False,
            )
            .sign(private_key, hashes.SHA256(), default_backend())
        )

        with open(self.ca_key_path, "wb") as f:
            f.write(private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption(),
            ))

        with open(self.ca_cert_path, "wb") as f:
            f.write(cert.public_bytes(serialization.Encoding.PEM))

    def _create_ca_fallback(self) -> None:
        """Fallback CA creation using openssl command."""
        import subprocess
        os.makedirs(self._cert_dir, exist_ok=True)
        subprocess.run([
            "openssl", "req", "-x509", "-new", "-nodes",
            "-newkey", "rsa:2048",
            "-keyout", self.ca_key_path,
            "-out", self.ca_cert_path,
            "-days", str(self._ca_validity_days),
            "-subj", "/C=CN/ST=Local/L=Local/O=HostForge Local CA/CN=HostForge Local CA",
        ], check=True, capture_output=True)

    def get_domain_cert(self, domain: str) -> Tuple[str, str]:
        """Get or create a certificate for the given domain."""
        cert_path = os.path.join(self._cert_dir, f"{domain}.crt")
        key_path = os.path.join(self._cert_dir, f"{domain}.key")

        if os.path.exists(cert_path) and os.path.exists(key_path):
            return cert_path, key_path

        self._create_domain_cert(domain, cert_path, key_path)
        return cert_path, key_path

    def _create_domain_cert(self, domain: str, cert_path: str, key_path: str) -> None:
        """Create a domain certificate signed by the local CA."""
        if not HAS_CRYPTOGRAPHY:
            self._create_domain_cert_fallback(domain, cert_path, key_path)
            return

        self.ensure_ca()

        # Load CA key and cert
        with open(self.ca_key_path, "rb") as f:
            ca_key = serialization.load_pem_private_key(f.read(), password=None, backend=default_backend())
        with open(self.ca_cert_path, "rb") as f:
            ca_cert = x509.load_pem_x509_certificate(f.read(), default_backend())

        # Generate domain key
        domain_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
            backend=default_backend(),
        )

        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, "CN"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "HostForge Local"),
            x509.NameAttribute(NameOID.COMMON_NAME, domain),
        ])

        now = datetime.now(timezone.utc)
        san_names = [x509.DNSName(domain), x509.DNSName(f"*.{domain}")]
        # Add localhost and 127.0.0.1
        san_names.extend([
            x509.DNSName("localhost"),
            x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
            x509.IPAddress(ipaddress.IPv6Address("::1")),
        ])

        cert = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(ca_cert.subject)
            .public_key(domain_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now)
            .not_valid_after(now + timedelta(days=self._cert_validity_days))
            .add_extension(
                x509.SubjectAlternativeName(san_names),
                critical=False,
            )
            .add_extension(
                x509.ExtendedKeyUsage([
                    ExtendedKeyUsageOID.SERVER_AUTH,
                    ExtendedKeyUsageOID.CLIENT_AUTH,
                ]),
                critical=False,
            )
            .add_extension(
                x509.BasicConstraints(ca=False, path_length=None),
                critical=True,
            )
            .sign(ca_key, hashes.SHA256(), default_backend())
        )

        with open(key_path, "wb") as f:
            f.write(domain_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption(),
            ))

        with open(cert_path, "wb") as f:
            f.write(cert.public_bytes(serialization.Encoding.PEM))

    def _create_domain_cert_fallback(self, domain: str, cert_path: str, key_path: str) -> None:
        """Fallback domain cert creation using openssl."""
        import subprocess
        self.ensure_ca()

        # Generate CSR
        subprocess.run([
            "openssl", "req", "-new", "-nodes",
            "-newkey", "rsa:2048",
            "-keyout", key_path,
            "-out", f"{key_path}.csr",
            "-subj", f"/C=CN/O=HostForge Local/CN={domain}",
        ], check=True, capture_output=True)

        # Sign with CA
        subprocess.run([
            "openssl", "x509", "-req",
            "-in", f"{key_path}.csr",
            "-CA", self.ca_cert_path,
            "-CAkey", self.ca_key_path,
            "-CAcreateserial",
            "-out", cert_path,
            "-days", str(self._cert_validity_days),
            "-extfile", "/dev/stdin",
        ], input=f"subjectAltName=DNS:{domain},DNS:*.{domain},DNS:localhost,IP:127.0.0.1".encode(),
           check=True, capture_output=True)

        # Cleanup CSR
        try:
            os.remove(f"{key_path}.csr")
        except OSError:
            pass

    def get_ssl_context(self, domain: str) -> ssl.SSLContext:
        """Get an SSL context for the given domain."""
        cert_path, key_path = self.get_domain_cert(domain)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert_path, key_path)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        return ctx

    def install_ca_instructions(self) -> str:
        """Return instructions for installing the CA certificate."""
        ca_path = self.ca_cert_path
        instructions = f"""
╔══════════════════════════════════════════════════════════════╗
║          HostForge CA Certificate Installation              ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  CA Certificate: {ca_path:<42s} ║
║                                                              ║
║  macOS:                                                      ║
║    1. Open Keychain Access                                   ║
║    2. File > Import Items > select the CA cert               ║
║    3. Find "HostForge Local CA" in System Roots              ║
║    4. Double-click > Trust > Always Trust                    ║
║                                                              ║
║  Windows:                                                    ║
║    1. Double-click the .crt file                             ║
║    2. Install Certificate > Local Machine                    ║
║    3. Place in "Trusted Root Certification Authorities"      ║
║                                                              ║
║  Linux (Ubuntu/Debian):                                      ║
║    sudo cp {ca_path} /usr/local/share/ca-certificates/       ║
║    sudo update-ca-certificates                               ║
║                                                              ║
║  Linux (Fedora/RHEL):                                        ║
║    sudo cp {ca_path} /etc/pki/ca-trust/source/anchors/       ║
║    sudo update-ca-trust                                      ║
║                                                              ║
║  Firefox (separate cert store):                              ║
║    1. Settings > Privacy & Security > View Certificates      ║
║    2. Authorities > Import > select the CA cert              ║
║    3. Check "Trust this CA to identify websites"             ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
"""
        return instructions
