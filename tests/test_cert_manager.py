"""Tests for HostForge certificate manager module."""

import os
import tempfile
import pytest
from hostforge.cert_manager import CertificateManager


class TestCertificateManager:
    """Test CertificateManager functionality."""

    def test_init_creates_cert_dir(self, tmp_path):
        """Test that cert directory is created on init."""
        cert_dir = str(tmp_path / "certs")
        mgr = CertificateManager(cert_dir=cert_dir)
        assert os.path.exists(cert_dir)

    def test_ca_paths(self, tmp_path):
        """Test CA certificate and key paths."""
        cert_dir = str(tmp_path / "certs")
        mgr = CertificateManager(cert_dir=cert_dir)
        assert mgr.ca_cert_path.endswith("hostforge-ca.crt")
        assert mgr.ca_key_path.endswith("hostforge-ca.key")

    def test_ca_not_exists_initially(self, tmp_path):
        """Test CA doesn't exist before creation."""
        cert_dir = str(tmp_path / "certs")
        mgr = CertificateManager(cert_dir=cert_dir)
        assert not mgr.ca_exists

    def test_install_ca_instructions(self, tmp_path):
        """Test CA installation instructions generation."""
        cert_dir = str(tmp_path / "certs")
        mgr = CertificateManager(cert_dir=cert_dir)
        instructions = mgr.install_ca_instructions()
        assert "HostForge CA Certificate Installation" in instructions
        assert "macOS" in instructions
        assert "Windows" in instructions
        assert "Linux" in instructions
        assert "Firefox" in instructions
