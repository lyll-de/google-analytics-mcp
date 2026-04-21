#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
VENV_DIR="${VENV_DIR:-$WORKSPACE_DIR/.venv}"
CONFIG_PATH="${CODEX_CONFIG_PATH:-/root/.codex/config.toml}"
DEFAULT_CREDENTIALS_PATH="/secrets/google-application-credentials.json"
export GOOGLE_APPLICATION_CREDENTIALS="${GOOGLE_APPLICATION_CREDENTIALS:-$DEFAULT_CREDENTIALS_PATH}"

mkdir -p /root/.codex

if [ ! -d "$WORKSPACE_DIR" ]; then
  echo "Workspace directory not found: $WORKSPACE_DIR" >&2
  exit 1
fi

if [ ! -x "$VENV_DIR/bin/python" ]; then
  python3 -m venv "$VENV_DIR"
fi

"$VENV_DIR/bin/python" -m pip install --upgrade pip setuptools wheel

PYPROJECT_HASH_FILE="$VENV_DIR/.analytics-mcp-pyproject.sha256"
CURRENT_PYPROJECT_HASH="$(sha256sum "$WORKSPACE_DIR/pyproject.toml" | awk '{print $1}')"
INSTALLED_PYPROJECT_HASH=""

if [ -f "$PYPROJECT_HASH_FILE" ]; then
  INSTALLED_PYPROJECT_HASH="$(cat "$PYPROJECT_HASH_FILE")"
fi

if [ "$CURRENT_PYPROJECT_HASH" != "$INSTALLED_PYPROJECT_HASH" ]; then
  "$VENV_DIR/bin/python" -m pip install -e "$WORKSPACE_DIR"
  printf '%s' "$CURRENT_PYPROJECT_HASH" > "$PYPROJECT_HASH_FILE"
fi

CONFIGURE_CODEX_ARGS=(
  --config "$CONFIG_PATH"
  --python "$VENV_DIR/bin/python"
  --credentials "$GOOGLE_APPLICATION_CREDENTIALS"
)

if [ -n "${CLARITY_API_TOKEN:-}" ]; then
  CONFIGURE_CODEX_ARGS+=(--clarity-token "$CLARITY_API_TOKEN")
fi

python3 /usr/local/bin/configure_codex.py "${CONFIGURE_CODEX_ARGS[@]}"

if [ -f "$GOOGLE_APPLICATION_CREDENTIALS" ]; then
  echo "GOOGLE_APPLICATION_CREDENTIALS found at $GOOGLE_APPLICATION_CREDENTIALS"
else
  echo "GOOGLE_APPLICATION_CREDENTIALS not found at $GOOGLE_APPLICATION_CREDENTIALS" >&2
  echo "Mount your ADC JSON into ./secrets/google-application-credentials.json or override GOOGLE_APPLICATION_CREDENTIALS." >&2
fi

echo "Codex config: $CONFIG_PATH"
echo "analytics-mcp command: $VENV_DIR/bin/python -m analytics_mcp.server"

if [ -n "${CLARITY_API_TOKEN:-}" ]; then
  echo "clarity MCP configured from CLARITY_API_TOKEN"
else
  echo "clarity MCP left unchanged; set CLARITY_API_TOKEN to auto-configure it"
fi

exec "$@"
