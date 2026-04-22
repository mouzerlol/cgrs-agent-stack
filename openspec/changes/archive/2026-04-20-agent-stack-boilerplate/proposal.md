## Why

The cgrs agent stack needs a reproducible, production-grade boilerplate for running pi coding agents in Docker containers, orchestrated by a deterministic Python harness. This foundation must be in place before any agent logic can be developed.

## What Changes

- Add `agents/base/` — shared Docker base image (`node:24-slim` + tini + uv + pi@0.67.68)
- Add `agents/assistant-to-the-manager/` — first agent: reads cgrs.co.nz work tasks, evaluates actions, posts comments
- Add `shared/` — `cgrs-pi-rpc` uv package: Python RPC client for spawning pi subprocesses in RPC mode
- Add `docker-compose.yml` — orchestrates all agent containers; each idles on tini + sleep infinity
- Add `Makefile` — stack lifecycle (`up`, `down`, `build`, `rebuild`, `clean`), per-agent ops (`run`, `shell`, `logs`)
- Add `pyproject.toml` (workspace root) + `uv.lock` — uv workspace managing all Python packages
- Add per-agent `.env.example` + `.envrc` — per-agent API keys, model config, cgrs API credentials

## Capabilities

### New Capabilities

- `pi-rpc-client`: Shared Python library for spawning pi in RPC mode, sending prompts via JSONL stdin, reading `agent_end` events, enforcing step timeouts, and surfacing errors
- `agent-container-base`: Docker base image recipe — node:24-slim, tini, uv, pi pinned at 0.67.68, non-root user
- `agent-workflow-harness`: Per-agent Python workflow runner pattern — multi-step orchestration with JSON inter-step data passing and schema validation between steps
- `docker-stack-orchestration`: docker-compose service definitions and Makefile targets for full stack lifecycle
- `per-agent-env-config`: Per-agent environment configuration pattern using `.envrc` (direnv) + `.env` + `.env.example`
- `assistant-to-the-manager-agent`: First concrete agent — 3-step workflow reading cgrs work tasks, evaluating comments, posting them back to the API

### Modified Capabilities

## Impact

- New top-level directories: `agents/`, `shared/`, `openspec/`
- New root files: `docker-compose.yml`, `Makefile`, `pyproject.toml`, `uv.lock`, `.dockerignore`
- Dependencies introduced: Docker, uv, pi@0.67.68 (npm), tini, MiniMax API (via pi provider config)
- External dependency: cgrs-cli (separate uv project, installed into agent container — stub only at this stage)
