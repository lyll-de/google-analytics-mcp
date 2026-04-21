"""Tests for docker/configure_codex.py."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "docker" / "configure_codex.py"
SPEC = importlib.util.spec_from_file_location("configure_codex", MODULE_PATH)
assert SPEC and SPEC.loader
configure_codex = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(configure_codex)


class TestConfigureCodex(unittest.TestCase):
    def test_update_config_adds_managed_sections(self) -> None:
        existing = '[mcp_servers.playwright]\ncommand = "npx"\n'

        updated = configure_codex.update_config(
            content=existing,
            python_path="/workspace/.venv/bin/python",
            credentials_path="/secrets/google-application-credentials.json",
            clarity_token="clarity-token",
        )

        self.assertIn('[mcp_servers.playwright]\ncommand = "npx"', updated)
        self.assertIn('[mcp_servers.analytics-mcp]', updated)
        self.assertIn('command = "/workspace/.venv/bin/python"', updated)
        self.assertIn(
            'GOOGLE_APPLICATION_CREDENTIALS = "/secrets/google-application-credentials.json"',
            updated,
        )
        self.assertIn('[mcp_servers.clarity]', updated)
        self.assertIn('@microsoft/clarity-mcp-server', updated)
        self.assertIn('CLARITY_API_TOKEN = "clarity-token"', updated)

    def test_update_config_replaces_existing_managed_sections(self) -> None:
        existing = """
[mcp_servers.analytics-mcp]
command = "/old/python"
args = ["-m", "analytics_mcp.server"]
env = { GOOGLE_APPLICATION_CREDENTIALS = "/old/creds.json" }

[mcp_servers.clarity]
command = "npx"
args = ["-y", "@microsoft/clarity-mcp-server"]
env = { CLARITY_API_TOKEN = "old-token" }
""".strip()

        updated = configure_codex.update_config(
            content=existing,
            python_path="/new/python",
            credentials_path="/new/creds.json",
            clarity_token="new-token",
        )

        self.assertNotIn('/old/python', updated)
        self.assertNotIn('/old/creds.json', updated)
        self.assertNotIn('old-token', updated)
        self.assertEqual(updated.count('[mcp_servers.analytics-mcp]'), 1)
        self.assertEqual(updated.count('[mcp_servers.clarity]'), 1)

    def test_update_config_keeps_existing_clarity_when_token_missing(self) -> None:
        existing = """
[mcp_servers.clarity]
command = "npx"
args = ["-y", "@microsoft/clarity-mcp-server"]
env = { CLARITY_API_TOKEN = "existing-token" }
""".strip()

        updated = configure_codex.update_config(
            content=existing,
            python_path="/workspace/.venv/bin/python",
            credentials_path="/secrets/google-application-credentials.json",
            clarity_token=None,
        )

        self.assertIn('CLARITY_API_TOKEN = "existing-token"', updated)
        self.assertEqual(updated.count('[mcp_servers.clarity]'), 1)
        self.assertIn('[mcp_servers.analytics-mcp]', updated)


if __name__ == "__main__":
    unittest.main()
