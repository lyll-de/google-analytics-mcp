#!/usr/bin/env python3
"""Update ~/.codex/config.toml with repo-managed MCP servers."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


ANALYTICS_SECTION_HEADER = "[mcp_servers.analytics-mcp]"
CLARITY_SECTION_HEADER = "[mcp_servers.clarity]"


def quote(value: str) -> str:
    """Return a TOML-safe quoted string."""
    return json.dumps(value)


def build_analytics_section(python_path: str, credentials_path: str) -> str:
    return "\n".join(
        [
            ANALYTICS_SECTION_HEADER,
            f"command = {quote(python_path)}",
            'args = ["-m", "analytics_mcp.server"]',
            (
                "env = { "
                f"GOOGLE_APPLICATION_CREDENTIALS = {quote(credentials_path)} "
                "}"
            ),
        ]
    )


def build_clarity_section(clarity_token: str) -> str:
    return "\n".join(
        [
            CLARITY_SECTION_HEADER,
            'command = "npx"',
            'args = ["-y", "@microsoft/clarity-mcp-server"]',
            f"env = {{ CLARITY_API_TOKEN = {quote(clarity_token)} }}",
        ]
    )


def replace_section(content: str, section_header: str, section: str) -> str:
    lines = content.splitlines()
    output: list[str] = []
    skipping = False
    section_prefix = f"{section_header[:-1]}."

    for line in lines:
        stripped = line.strip()
        is_section = stripped.startswith("[") and stripped.endswith("]")

        if skipping:
            if is_section and stripped != section_header and not stripped.startswith(section_prefix):
                skipping = False
            else:
                continue

        if stripped == section_header or stripped.startswith(section_prefix):
            skipping = True
            continue

        output.append(line)

    cleaned = "\n".join(output).strip()
    if cleaned:
        return f"{cleaned}\n\n{section}\n"
    return f"{section}\n"


def update_config(
    content: str,
    python_path: str,
    credentials_path: str,
    clarity_token: str | None = None,
) -> str:
    updated = replace_section(
        content=content,
        section_header=ANALYTICS_SECTION_HEADER,
        section=build_analytics_section(python_path, credentials_path),
    )

    if clarity_token:
        updated = replace_section(
            content=updated,
            section_header=CLARITY_SECTION_HEADER,
            section=build_clarity_section(clarity_token),
        )

    return updated


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--python", required=True)
    parser.add_argument("--credentials", required=True)
    parser.add_argument("--clarity-token")
    args = parser.parse_args()

    config_path = Path(args.config)
    config_path.parent.mkdir(parents=True, exist_ok=True)

    existing = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
    clarity_token = args.clarity_token.strip() if args.clarity_token else None
    updated = update_config(
        content=existing,
        python_path=args.python,
        credentials_path=args.credentials,
        clarity_token=clarity_token,
    )
    config_path.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
