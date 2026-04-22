## Why

The `assistant-to-the-manager` agent's skills already document `cgrs` CLI commands for reading tasks and posting comments, but the CLI is not installed or authenticated inside the container — making the agent non-functional against production. The cgrs-cli is now fully functional locally and this is the right time to close that gap.

## What Changes

- Expand the Docker build context from `cgrs-agent-stack/` to the monorepo root so `cgrs-cli` can be bind-mounted during build
- Fix the Dockerfile install path (`../../../cgrs-cli` → `cgrs-cli`) and remove the `|| true` silent failure
- Replace `CGRS_OAUTH_TOKEN` in the agent's `.env` with `CGRS_API_KEY` (env var auth bypasses config file lookup entirely)
- Remove `CGRS_API_BASE_URL` from `.env` (already covered by `api_url` in config or `CGRS_API_URL` env var)
- Update `docker-compose.yml` build context and fix COPY paths in Dockerfile to match

## Capabilities

### New Capabilities

- `cgrs-cli-agent-access`: cgrs-cli installed in the agent container and authenticated via `CGRS_API_KEY` env var, enabling the agent to call `cgrs tasks list`, `cgrs tasks get`, and `cgrs tasks comment` via its bash tool

### Modified Capabilities

- `per-agent-env-config`: `CGRS_API_KEY` replaces `CGRS_OAUTH_TOKEN`; env var auth strategy is now confirmed

## Impact

- `agents/assistant-to-the-manager/Dockerfile` — build context expansion, install path fix, drop `|| true`
- `docker-compose.yml` — build context changed to `..` (monorepo root), COPY paths adjusted
- `agents/assistant-to-the-manager/.env` and `.env.example` — new key, stale keys removed
