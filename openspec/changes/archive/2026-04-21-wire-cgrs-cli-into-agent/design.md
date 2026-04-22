## Context

The `assistant-to-the-manager` agent runs inside Docker with `pi --mode rpc --tools bash`. Its skills already document `cgrs` CLI commands (`cgrs tasks list`, `cgrs tasks get`, `cgrs tasks comment`) — so the skill layer is correct. The agent cannot currently run those commands because `cgrs` is not installed in the container and auth credentials are not available to it.

The cgrs-cli is a Python package at `~/Projects/cgrs/cgrs-cli` in the local monorepo. It reads auth from `~/.cgrs/config.toml` or from env vars. `CGRS_API_KEY` as an env var bypasses the config file entirely (confirmed in `cgrs_cli/config.py`).

The Docker build context is currently `cgrs-agent-stack/`. The Dockerfile's `--mount=type=bind,source=../../../cgrs-cli` resolves to a path three levels above the monorepo — nothing is there. The `|| true` silently swallows this failure.

## Goals / Non-Goals

**Goals:**
- `cgrs` binary available in PATH inside the container
- Agent can authenticate against production using a service account API key
- Build fails loudly if cgrs-cli is missing (not silently)

**Non-Goals:**
- Publishing cgrs-cli to PyPI (future work)
- Volume-mounting the host's `~/.cgrs/config.toml` (env var approach is cleaner)
- Any changes to agent skills, workflow logic, or system prompt

## Decisions

**Build context: expand to monorepo root**

The Dockerfile's bind mount can only reference paths within or relative to the build context. `cgrs-cli` lives one level above `cgrs-agent-stack`, so the build context must be `..` (monorepo root). All `COPY` paths in the Dockerfile are updated to prefix with `cgrs-agent-stack/`.

Alternative considered: copy cgrs-cli into the agent-stack directory before build. Rejected — introduces a manual sync step and pollutes the repo layout.

**Auth: `CGRS_API_KEY` env var**

`cgrs_cli/config.py`'s `require()` function exits early if `CGRS_API_KEY` is set — no config file needed. This is simpler than mounting `~/.cgrs` into the container (avoids home-dir mapping, works in any deploy environment, no file permission issues).

`CGRS_API_KEY` is added to `.env` (gitignored) and `.env.example` (with a placeholder).

**Install: drop `|| true`**

Silent failure masks broken builds. If cgrs-cli is not at the expected path, the build should fail immediately. The `|| true` is removed.

## Risks / Trade-offs

[Path coupling] The monorepo layout must stay stable — `cgrs-cli` at `../cgrs-cli` relative to `cgrs-agent-stack`. → Acceptable for now; replace with PyPI install when cgrs-cli is packaged.

[API key in .env] The key is a long-lived service account credential stored in a local file. → `.env` is gitignored; acceptable for local/dev. For production, move to Docker secrets or a secrets manager.

[Build context size] Expanding context to `..` includes all monorepo directories in the Docker build context, which could slow builds. → Add a `.dockerignore` at the monorepo root to exclude irrelevant directories (`cgrs-api`, `cgrs-frontend`, `cgrs-iac`, `.venv`, `node_modules`, etc.).

## Migration Plan

1. Add `.dockerignore` at monorepo root (keep build context lean)
2. Update `docker-compose.yml` build context to `..`
3. Fix Dockerfile: update COPY paths, fix bind mount source, drop `|| true`
4. Update `.env` and `.env.example`: add `CGRS_API_KEY`, remove `CGRS_OAUTH_TOKEN`
5. Rebuild image: `docker compose build assistant-to-the-manager`
6. Smoke test: `docker compose run --rm assistant-to-the-manager cgrs tasks list --format json`

Rollback: revert docker-compose.yml context and Dockerfile changes — no data is affected.

## Open Questions

- Does `cgrs tasks list --stale --days 5` exist yet in the CLI? The skill documents it but it may not be implemented. Verify before declaring the agent fully functional.
