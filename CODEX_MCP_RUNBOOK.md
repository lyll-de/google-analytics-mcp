# Codex MCP Runbook

This file is a local runbook for future Codex threads in this workspace.

## Ground Truth

- Do all MCP work through Docker from this repo root: [C:\Git\google-analytics-mcp](C:\Git\google-analytics-mcp)
- Do not rely on Windows host config or WSL config as the main runtime
- The real Codex runtime for this project is the Docker service from [compose.yaml](C:\Git\google-analytics-mcp\compose.yaml)
- Local Google Analytics MCP repo is this repo itself
- Google Analytics property already validated: `properties/397808609`
- Current working GA4 credentials source: `/home/kamika/projects/Ads-Mcp/secrets/google-ads-service-account.json`
- Stable credentials path inside the marketing-control Docker runtime: `/tmp/ads-sa.json`
- Older repo ADC files such as `/secrets/google-application-credentials.json` and
  `$HOME/.config/gcloud/application_default_credentials.json` may be stale or revoked
- Container Codex config path: `/root/.codex/config.toml`

## Start Point

From repo root, use:

```powershell
docker compose run --rm codex bash
```

That starts the same container runtime where:

- `/workspace` = this repo
- `/workspace/.venv` = local Python environment for the GA MCP
- `analytics-mcp` is auto-registered by the Docker entrypoint
- default repo wiring may point `GOOGLE_APPLICATION_CREDENTIALS` to
  `/secrets/google-application-credentials.json`; for current GA4 analysis prefer
  the `Ads-Mcp` service account described below

## Quick Health Check

Run this first:

```powershell
docker compose run --rm codex bash -lc "codex mcp list && echo __SEP__ && codex mcp get analytics-mcp && echo __SEP__ && codex mcp get clarity"
```

Expected outcome:

- `analytics-mcp` is `enabled`
- `clarity` is `enabled`
- `analytics-mcp` command points to `/workspace/.venv/bin/python`
- `analytics-mcp` args are `-m analytics_mcp.server`
- `clarity` command is `npx`

## Google Analytics MCP

### What is already set up

- Local repo-based MCP, not `pipx`
- Docker entrypoint creates `/workspace/.venv`
- Docker entrypoint installs this repo with `pip install -e /workspace`
- Docker entrypoint writes `analytics-mcp` into `/root/.codex/config.toml`

### Fast check that GA credentials are present

```powershell
docker compose run --rm -T -v /home/kamika/projects/Ads-Mcp/secrets/google-ads-service-account.json:/tmp/ads-sa.json:ro -e GOOGLE_APPLICATION_CREDENTIALS=/tmp/ads-sa.json codex bash -lc "printf 'GOOGLE_APPLICATION_CREDENTIALS='; echo $GOOGLE_APPLICATION_CREDENTIALS; test -f /tmp/ads-sa.json && echo credentials_ok || echo credentials_missing"
```

### Current working GA4 credential path

For GA4 reads, start with the Google Ads service account that is already shared
with the marketing-control workspace:

```bash
export GOOGLE_APPLICATION_CREDENTIALS=/home/kamika/projects/Ads-Mcp/secrets/google-ads-service-account.json
export GA4_PROPERTY=properties/397808609
```

This is the path used by
`/home/kamika/projects/marketing-control-workspace/runtime/codex/mcp_registry.yaml`,
where it is mounted into the GA4 Docker runtime as `/tmp/ads-sa.json`.

Do not start with:

- `/workspace/secrets/google-application-credentials.json`
- `/home/kamika/.config/gcloud/application_default_credentials.json`
- `gcloud auth application-default login`

Those user OAuth/ADC tokens have failed with `invalid_grant`, and the default
`gcloud` OAuth app can be blocked by Google as "App blocked". If user OAuth is
really needed later, use the repo OAuth client JSON with `--client-id-file`, not
the default gcloud client.

### Fast direct GA4 smoke test with the working service account

```bash
GOOGLE_APPLICATION_CREDENTIALS=/home/kamika/projects/Ads-Mcp/secrets/google-ads-service-account.json \
/tmp/ga4-report-venv/bin/python - <<'PY'
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import DateRange, Metric, RunReportRequest

client = BetaAnalyticsDataClient()
response = client.run_report(
    RunReportRequest(
        property="properties/397808609",
        metrics=[Metric(name="sessions")],
        date_ranges=[DateRange(start_date="7daysAgo", end_date="yesterday")],
    )
)
print(response.rows[0].metric_values[0].value if response.rows else "0")
PY
```

### Fast check that the local GA MCP can start

```powershell
docker compose run --rm codex bash -lc "/workspace/.venv/bin/python -m analytics_mcp.server"
```

If it hangs quietly, that is usually fine for an STDIO MCP server. Stop it manually.

### If GA stops working

Check in this order:

1. Is Docker working?
2. Does `/home/kamika/projects/Ads-Mcp/secrets/google-ads-service-account.json` exist?
3. Does `codex mcp list` still show `analytics-mcp` as enabled?
4. Does `/workspace/.venv/bin/python -m analytics_mcp.server` start?
5. Can GA API still return data for `properties/397808609`?

## Fallback: Direct GA4 API Without MCP

Use this only as a fallback when the Docker/MCP runtime is unstable or blocked.
It is not the default path for this workspace. The preferred route remains the
Docker-based MCP flow above.

### When this fallback is appropriate

- MCP is misconfigured or unavailable
- Docker runtime is broken or too slow to unblock an urgent analysis
- Repo credentials are stale but local ADC is still valid
- A one-off custom report is easier to script directly

### Known working direct path

- Credentials: `/home/kamika/projects/Ads-Mcp/secrets/google-ads-service-account.json`
- Property: `properties/397808609`
- Python venv used successfully in this workspace: `/tmp/ga4-report-venv`

### Minimal setup

If the temporary venv does not exist yet:

```bash
python3 -m venv /tmp/ga4-report-venv
/tmp/ga4-report-venv/bin/pip install google-analytics-data==0.20.0 google-auth~=2.40
```

### Minimal smoke test

```bash
GOOGLE_APPLICATION_CREDENTIALS=/home/kamika/projects/Ads-Mcp/secrets/google-ads-service-account.json /tmp/ga4-report-venv/bin/python - <<'PY'
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import DateRange, Metric, RunReportRequest

client = BetaAnalyticsDataClient()
response = client.run_report(
    RunReportRequest(
        property="properties/397808609",
        dimensions=[],
        metrics=[Metric(name="sessions")],
        date_ranges=[DateRange(start_date="7daysAgo", end_date="yesterday")],
    )
)
print(response)
PY
```

### Practical tradeoff versus MCP

- Same underlying Google Analytics Data API
- More control for custom scripted analysis and exports
- No dependency on Codex MCP registration or Docker health
- More manual work: filters, error handling, pagination, and post-processing are
  your responsibility
- GA4 API limits and schema compatibility rules still apply

### Credential note

- The repo credential file may be stale even when the `Ads-Mcp` service account works
- If direct GA4 calls fail with `invalid_grant`, you are probably using a user
  OAuth/ADC file by mistake; switch back to
  `/home/kamika/projects/Ads-Mcp/secrets/google-ads-service-account.json`
- Avoid plain `gcloud auth application-default login`; Google's default gcloud
  OAuth app can be blocked for the Analytics scope. If OAuth is unavoidable,
  use `--client-id-file=/home/kamika/projects/google-analytics-mcp/secrets/1.json`
  with the required Analytics readonly scope.

## Clarity MCP

### Important runtime note

- Clarity must be available inside the Docker Codex runtime
- Host `~/.codex/config.toml` or WSL `~/.codex/config.toml` is not enough by itself
- The container uses its own config at `/root/.codex/config.toml`

### Fast check

```powershell
docker compose run --rm codex bash -lc "codex mcp get clarity"
```

Expected shape:

- transport: `stdio`
- command: `npx`
- package: `@microsoft/clarity-mcp-server`

### If Clarity is missing

Re-add it inside the container runtime:

```powershell
docker compose run --rm codex codex mcp add clarity --env CLARITY_API_TOKEN=YOUR_TOKEN
```

Then verify:

```powershell
docker compose run --rm codex bash -lc "codex mcp list && echo __SEP__ && codex mcp get clarity"
```

## Known Pitfalls

- There are three possible Codex configs in play: Windows host, WSL, Docker container. For this project, trust the Docker one.
- If a tool works in WSL but not in Docker, the Docker config is the one that matters.
- `begin_checkout` is not properly tracked in GA4 here; current funnel analysis used the custom event `подцель_начинается_checkout`.
- Some GA4 ratios here use `add_to_cart events / sessions`, not unique session conversion.

## Known Good Commands

### Open a shell in the right runtime

```powershell
docker compose run --rm codex bash
```

### Show container Codex config

```powershell
docker compose run --rm codex bash -lc "sed -n '1,220p' /root/.codex/config.toml"
```

### Show both MCP servers

```powershell
docker compose run --rm codex bash -lc "codex mcp list"
```

### Run one-off Python against the same credentials and environment

```powershell
@'
print("hello from container")
'@ | docker compose run --rm -T codex /workspace/.venv/bin/python -
```

## Current Business Context

- Active ecommerce diagnosis topic: low mobile `purchase / add_to_cart`
- Strongest finding so far: biggest leak is before or at checkout start on mobile
- Secondary finding: part of mobile paid traffic is weak, but not enough to explain the whole gap
- Clarity sample on cart sessions was still small; revisit when more recordings accumulate
- If deeper technical proof is needed later, next source is backend logs
