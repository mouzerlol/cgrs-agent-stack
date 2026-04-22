## Context

This project runs scheduled, multi-step agentic workflows using pi coding agents inside Docker containers. Each agent is a separate container with its own identity (system prompt, tools, model). A Python harness drives the workflow deterministically — spawning pi subprocesses per step, passing JSON between steps, validating outputs. The stack is triggered by macOS launchd.

There are no existing files to migrate. This is a greenfield boilerplate. The first agent is `assistant-to-the-manager`, which reads cgrs.co.nz work tasks and posts comments.

## Goals / Non-Goals

**Goals:**
- Reproducible, production-grade Docker boilerplate for pi agents
- uv workspace managing all Python dependencies cleanly
- Per-agent isolation: env config, API keys, model selection, pi identity
- Makefile covering full stack lifecycle with no tribal knowledge required
- Shared `cgrs-pi-rpc` library installable as a uv package from within the container build

**Non-Goals:**
- CI/CD pipeline (out of scope for boilerplate)
- cgrs-cli implementation (separate project, stubbed here)
- Monitoring, alerting, or observability beyond stdout/stderr logs
- Windows or Linux host support (macOS + launchd is the target)

## Decisions

### D1: tini + sleep infinity for container idle
Containers must be running for `docker exec` (launchd trigger). `tini` as PID 1 handles zombie subprocess reaping — critical because pi spawns Node subprocesses per step. `sleep infinity` as the idle command.

**Alternatives considered:** supervisord (overkill, adds complexity), bare `sleep infinity` (no init process, zombie risk with pi subprocesses).

### D2: node:24-slim as base image
`node:24-slim` is Debian-based — uv and compiled Python packages work without glibc workarounds. `node:24-alpine` saves ~50MB but causes compatibility issues with uv and potential future C-extension dependencies.

**Alternatives considered:** `python:3.12-slim` with Node added (inverted dependency ordering, heavier), `node:24-alpine` (glibc issues).

### D3: uv workspace for Python dependency management
A single `uv.lock` at the project root manages all packages consistently. `shared/cgrs-pi-rpc` is a workspace member installed into each agent container via `uv sync --package <agent>`. No pip, no poetry.

**Alternatives considered:** Per-agent isolated lockfiles (drift risk across agents), volume-mounting `pi_rpc.py` (dev ergonomics only, breaks in production).

### D4: Build context is project root
Each agent Dockerfile uses `context: .` in docker-compose so it can `COPY shared/ /shared/` and `COPY agents/<name>/ /app/`. This requires a well-crafted `.dockerignore` to keep build contexts lean.

**Alternatives considered:** Per-agent build context (can't access `shared/`).

### D5: Per-agent .envrc + .env
Each agent has its own `.env` (gitignored, read by `docker-compose env_file:`) and `.envrc` (direnv, uses `dotenv` directive to load `.env` into the shell). One file serves both purposes. A `.env.example` is committed as the template.

This allows different API keys per agent and supports running the same stack across multiple machines with different credentials.

**Alternatives considered:** Single root `.env` (blocks per-agent key isolation), per-agent `.envrc` only (compose can't read `.envrc` natively).

### D6: pi pinned at 0.67.68
Scheduled batch jobs must not break due to silent upstream changes. Pin explicitly; upgrade intentionally.

### D7: JSON baked into prompt for inter-step data
Step N output (JSON string) is baked directly into the step N+1 prompt string. Payload sizes for cgrs ticket data are small. No temp files, no shared state, no extra infrastructure.

**Alternatives considered:** Shared temp file in container (adds file I/O, cleanup concerns), structured IPC channel (over-engineered for current scale).

### D8: MiniMax M2.7 as default model
Confirmed working with pi. Model config lives in per-agent `.env` and `.pi/settings.json`. `ANTHROPIC_API_KEY` is replaced by MiniMax credentials (exact env var names to be confirmed and added to `.env.example`).

### D9: cgrs skills namespaced under cgrs/ directory
Pi supports directory-per-skill (each containing a `SKILL.md`). Agent skills that interact with cgrs.co.nz are grouped under `.pi/skills/cgrs/` to distinguish them from generic skills.

### D10: cgrs-cli stubbed in Dockerfile
The cgrs CLI is a separate uv-managed project. The agent Dockerfile includes a commented `TODO` install step. When the CLI has a published release (git tag or PyPI), the stub is replaced.

## Risks / Trade-offs

[Build context size] → `.dockerignore` must exclude `docs/`, `openspec/`, `.git/`, other agent directories, `*.md`. Mitigate: add `.dockerignore` as a first-class deliverable.

[tini not in node:24-slim by default] → Install via `apt-get install -y tini` in base Dockerfile. Mitigate: pin tini version.

[MiniMax env var names unknown] → `.env.example` has `TODO` placeholders. Mitigate: user to supply values before first run; harness will fail fast if vars are unset.

[cgrs OAuth — no token management yet] → CLI will handle token refresh internally. For now, `.env.example` documents a placeholder. Mitigate: design CLI interface first, then update skill.

[uv workspace Dockerfile install] → `uv sync --package <name>` inside Docker requires the full workspace to be COPYed in. Mitigate: `.dockerignore` excludes heavy files; build cache handles repeated builds.

## Open Questions

1. Exact MiniMax env var names expected by pi (MINIMAX_API_KEY? MINIMAX_GROUP_ID?)
2. cgrs-cli install method once available (git URL, PyPI, local wheel?)
3. cgrs OAuth token injection — env var in `.env`, or CLI login stored in a mounted volume?
4. launchd plist structure — one plist per agent workflow, or a dispatcher plist?
