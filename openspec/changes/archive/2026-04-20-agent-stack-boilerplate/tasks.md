## 1. Workspace & Root Setup

- [x] 1.1 Create root `pyproject.toml` declaring uv workspace with members `shared` and `agents/assistant-to-the-manager`
- [x] 1.2 Create `.dockerignore` excluding `.git/`, `openspec/`, `docs/`, `*.md`, `__pycache__/`, `*.pyc`, `agents/*/.env`
- [x] 1.3 Run `uv sync` at project root to generate `uv.lock`

## 2. Shared pi-rpc-client Package

- [x] 2.1 Create `shared/pyproject.toml` declaring package `cgrs-pi-rpc` with `requires-python = ">=3.11"` and hatchling build backend
- [x] 2.2 Create `shared/cgrs_pi_rpc.py` implementing `run_step(prompt, pi_flags, timeout)` — spawn, JSONL send, readline loop, `agent_end` detection, timeout enforcement, error event detection
- [x] 2.3 Implement `extract_text(agent_end_event)` helper in `shared/cgrs_pi_rpc.py`
- [x] 2.4 Define `StepError`, `StepTimeoutError`, `ExtractionError` exceptions in `shared/cgrs_pi_rpc.py`

## 3. Base Docker Image

- [x] 3.1 Create `agents/base/Dockerfile` from `node:24-slim`: install tini via apt, install uv, install `@mariozechner/pi-coding-agent@0.67.68` globally via npm, create `appuser`, set `ENTRYPOINT ["tini", "--"]`, set `CMD ["sleep", "infinity"]`

## 4. Agent Package Setup

- [x] 4.1 Create `agents/assistant-to-the-manager/pyproject.toml` as uv workspace member with dependency on `cgrs-pi-rpc` (path: `../../shared`)
- [x] 4.2 Create `agents/assistant-to-the-manager/.env.example` with all required vars: MiniMax credentials (TODO placeholders), cgrs API base URL, cgrs auth (TODO placeholder), `PI_CODING_AGENT_DIR=/app/.pi`
- [x] 4.3 Create `agents/assistant-to-the-manager/.envrc` with `dotenv` directive
- [x] 4.4 Add `agents/assistant-to-the-manager/.env` to `.gitignore`

## 5. Agent Docker Image

- [x] 5.1 Create `agents/assistant-to-the-manager/Dockerfile` from `cgrs-pi-base`: copy workspace root pyproject + uv.lock, copy `shared/`, copy agent directory to `/app/`, run `uv sync --package assistant-to-the-manager --no-dev`, set `PI_CODING_AGENT_DIR=/app/.pi`, set `WORKDIR /app`, add TODO comment for cgrs-cli install
- [x] 5.2 Verify Dockerfile builds successfully with `docker build`

## 6. Agent Pi Identity

- [x] 6.1 Create `agents/assistant-to-the-manager/.pi/SYSTEM.md` defining the assistant-to-the-manager persona
- [x] 6.2 Create `agents/assistant-to-the-manager/.pi/settings.json` with MiniMax M2.7 model config (TODO: confirm exact model string)
- [x] 6.3 Create stub `agents/assistant-to-the-manager/.pi/skills/cgrs/read-work-tasks/SKILL.md` describing how to use `cgrs-cli tasks list` (stub — CLI not yet implemented)
- [x] 6.4 Create stub `agents/assistant-to-the-manager/.pi/skills/cgrs/evaluate-actions/SKILL.md` describing action types and evaluation criteria
- [x] 6.5 Create stub `agents/assistant-to-the-manager/.pi/skills/cgrs/write-comments/SKILL.md` describing how to use `cgrs-cli ticket comment` (stub)

## 7. Workflow Runner

- [x] 7.1 Create `agents/assistant-to-the-manager/workflow_runner.py` with step 1: read-work-tasks prompt, pi_flags with `--tools bash --skill /app/.pi/skills/cgrs/read-work-tasks`, JSON schema validation of output
- [x] 7.2 Add step 2 to `workflow_runner.py`: short-circuit on empty step 1 output, evaluate-actions prompt with step 1 JSON embedded, JSON schema validation
- [x] 7.3 Add step 3 to `workflow_runner.py`: skip if step 2 empty, write-comments prompt with step 2 JSON embedded, validate output, log partial failures, exit non-zero on any failure
- [x] 7.4 Add per-step structured logging (step name, start, status, elapsed seconds) to `workflow_runner.py`
- [x] 7.5 Ensure `workflow_runner.py` exits 0 on success and non-zero on any step failure

## 8. Docker Compose & Makefile

- [x] 8.1 Create `docker-compose.yml` with `assistant-to-the-manager` service: `build.context: .`, `build.dockerfile: agents/assistant-to-the-manager/Dockerfile`, `env_file: agents/assistant-to-the-manager/.env`, `restart: unless-stopped`
- [x] 8.2 Create `Makefile` with targets: `up`, `down`, `build`, `rebuild`, `clean`
- [x] 8.3 Add per-agent targets to `Makefile`: `run agent=<name>`, `shell agent=<name>`, `logs agent=<name>`

## 9. Smoke Test

- [x] 9.1 Run `make build` and confirm all images build without errors
- [x] 9.2 Run `make up` and confirm the `assistant-to-the-manager` container reaches running state
- [x] 9.3 Run `make shell agent=assistant-to-the-manager` and verify `pi --version`, `uv --version`, and `whoami` (appuser) all return expected values
- [x] 9.4 Run `make down` and confirm clean teardown
