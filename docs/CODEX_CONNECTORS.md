# Codex Connectors on a New Machine

This repo can provision the two MCP servers used in the current workflow:

- `analytics-mcp` from the local source tree
- `clarity` from `@microsoft/clarity-mcp-server` when `CLARITY_API_TOKEN` is provided

The repo deliberately does **not** commit credentials, local reports, or temporary
analysis output. Copy those separately.

## What lives in Git

- `Dockerfile`, `compose.yaml`, and `docker/*` define the Codex runtime
- `analytics_mcp/*` contains the GA4 MCP source code
- `.env.example` shows which environment variables the runtime expects
- This document describes the bootstrap flow

## What does not live in Git

- `secrets/google-application-credentials.json`
- `.env`
- `output/`, `temp/`, `mockups/`
- local-only runbooks such as `CODEX_MCP_RUNBOOK.md`

## Prerequisites

Install on the target machine:

- Docker with Compose support
- Git
- a Codex account you can log into from inside the container
- GA4 credentials with access to the target property
- a Clarity API token if you want the Clarity connector enabled

## Files to prepare on the new machine

1. Clone the repository.
2. Copy `.env.example` to `.env`.
3. Fill in `CLARITY_API_TOKEN` if you want Clarity auto-configured.
4. Create `secrets/google-application-credentials.json` with the GA4 credentials file.

The container expects the credentials file at:

```text
/secrets/google-application-credentials.json
```

That path is wired by `compose.yaml`.

## First start

Build the runtime image:

```bash
docker compose build codex
```

If Codex is not authenticated in the container yet, open an interactive login once:

```bash
docker compose run --rm codex codex login
```

Then open the runtime shell:

```bash
docker compose run --rm codex bash
```

## What the container does automatically

On startup, `docker/entrypoint.sh` will:

- create `/workspace/.venv` if needed
- install this repo into that virtualenv with `pip install -e /workspace`
- write or update the `analytics-mcp` section in `/root/.codex/config.toml`
- write or update the `clarity` section too when `CLARITY_API_TOKEN` is set

Clarity is left untouched when no token is provided, so an existing container
volume keeps its last working Clarity configuration.

## Verification

Run these checks inside the container:

```bash
codex mcp list
codex mcp get analytics-mcp
codex mcp get clarity
```

Expected outcome:

- `analytics-mcp` is enabled and points to `/workspace/.venv/bin/python`
- `clarity` is enabled when `CLARITY_API_TOKEN` was supplied

You can also smoke-test the GA4 server process directly:

```bash
/workspace/.venv/bin/python -m analytics_mcp.server
```

It is a stdio server, so a quiet process start is normal.

## Recommended transfer checklist

1. Push the repo changes to Git.
2. On the target machine, clone the repo and check out the required branch.
3. Copy the GA4 credentials JSON into `secrets/`.
4. Create `.env` with the Clarity token if needed.
5. Run `docker compose build codex`.
6. Run `docker compose run --rm codex codex login` once if the container is not authenticated.
7. Run the verification commands above.
