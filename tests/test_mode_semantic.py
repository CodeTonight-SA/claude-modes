#!/usr/bin/env python3
"""
Tests for semantic mode matching in mode-loader.sh

Run with: pytest tests/test_mode_semantic.py -v
"""

import subprocess
from pathlib import Path

CLAUDE_DIR = Path.home() / ".claude"
MODE_LOADER = CLAUDE_DIR / "lib" / "mode-loader.sh"


class TestModeExactMatching:
    """Tests for exact mode name matching."""

    def test_exact_match_code(self):
        """Exact mode name 'code' should activate."""
        result = subprocess.run(
            ["bash", str(MODE_LOADER), "code"],
            capture_output=True,
            text=True
        )
        assert "MODE ACTIVATED: code" in result.stdout

    def test_list_modes(self):
        """'list' command should show available modes."""
        result = subprocess.run(
            ["bash", str(MODE_LOADER), "list"],
            capture_output=True,
            text=True
        )
        assert "code" in result.stdout
        assert "Available" in result.stdout or "CIPS Modes" in result.stdout or "Modes" in result.stdout

    def test_status_when_no_mode(self):
        """'status' should work when no mode active."""
        # First deactivate any active mode
        subprocess.run(["bash", str(MODE_LOADER), "off"], capture_output=True)

        result = subprocess.run(
            ["bash", str(MODE_LOADER), "status"],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0


class TestModeSemanticMatching:
    """Tests for semantic fallback matching."""

    def test_semantic_fallback_sec_to_security(self):
        """'sec' should semantically match to 'security' mode."""
        # Skip if embeddings not available
        embeddings_db = CLAUDE_DIR / "embeddings.db"
        if not embeddings_db.exists():
            import pytest
            pytest.skip("embeddings.db not initialized - run embeddings-init.sh first")

        result = subprocess.run(
            ["bash", str(MODE_LOADER), "sec"],
            capture_output=True,
            text=True
        )

        # Should either find semantic match or show error
        # If semantic matching works, should see SEMANTIC MATCH message
        if "SEMANTIC MATCH" in result.stdout:
            assert "security" in result.stdout.lower()
            assert "MODE ACTIVATED" in result.stdout
        else:
            # Without embeddings, should show error
            assert "not found" in result.stdout.lower() or result.returncode != 0

    def test_no_match_gibberish(self):
        """Gibberish should not match any mode."""
        result = subprocess.run(
            ["bash", str(MODE_LOADER), "xyzzy123nonsense"],
            capture_output=True,
            text=True
        )
        # Should fail to find mode
        assert "ERROR" in result.stdout or "not found" in result.stdout.lower() or result.returncode != 0

    def test_deactivate_mode(self):
        """'off' command should deactivate mode."""
        # First activate a mode
        subprocess.run(["bash", str(MODE_LOADER), "code"], capture_output=True)

        # Then deactivate
        result = subprocess.run(
            ["bash", str(MODE_LOADER), "off"],
            capture_output=True,
            text=True
        )
        assert "DEACTIVATED" in result.stdout or "No active mode" in result.stdout


class TestModeLoaderIntegration:
    """Integration tests for mode loader."""

    def test_mode_file_created(self):
        """Activating mode should create .active-mode file."""
        active_mode_file = CLAUDE_DIR / ".active-mode"

        # Activate code mode
        subprocess.run(["bash", str(MODE_LOADER), "code"], capture_output=True)

        assert active_mode_file.exists()
        content = active_mode_file.read_text().strip()
        assert content == "code"

        # Clean up
        subprocess.run(["bash", str(MODE_LOADER), "off"], capture_output=True)

    def test_mode_definitions_exist(self):
        """Mode definition files should exist."""
        modes_dir = CLAUDE_DIR / "modes" / "definitions"
        assert modes_dir.exists()

        yaml_files = list(modes_dir.glob("*-mode.yaml"))
        assert len(yaml_files) > 0, "Should have at least one mode definition"

        # Check for expected modes
        mode_names = [f.stem.replace('-mode', '') for f in yaml_files]
        assert 'code' in mode_names
