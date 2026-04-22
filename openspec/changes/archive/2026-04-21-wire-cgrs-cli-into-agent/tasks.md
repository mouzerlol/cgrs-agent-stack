## 1. Monorepo Root Prep

- [x] 1.1 Create `.dockerignore` at monorepo root (`~/Projects/cgrs/.dockerignore`) excluding `cgrs-api`, `cgrs-frontend`, `cgrs-iac`, all `.venv` and `node_modules` dirs

## 2. Docker Build Context

- [x] 2.1 Update `docker-compose.yml` build context from `.` to `..` (monorepo root)
- [x] 2.2 Update all `COPY` instructions in `agents/assistant-to-the-manager/Dockerfile` to prefix paths with `cgrs-agent-stack/` (e.g. `COPY cgrs-agent-stack/pyproject.toml /workspace/pyproject.toml`)

## 3. cgrs-cli Installation

- [x] 3.1 Fix bind mount source in Dockerfile: `source=../../../cgrs-cli` → `source=cgrs-cli`
- [x] 3.2 Remove `|| true` from the `uv pip install /cgrs-cli` line

## 4. Authentication

- [x] 4.1 Update `agents/assistant-to-the-manager/.env.example`: remove `CGRS_OAUTH_TOKEN` and `CGRS_API_BASE_URL`, add `CGRS_API_KEY=` with comment
- [x] 4.2 Update `agents/assistant-to-the-manager/.env`: remove `CGRS_OAUTH_TOKEN` and `CGRS_API_BASE_URL`, add `CGRS_API_KEY=<service-account-key>`

## 5. Verification

- [x] 5.1 Run `docker compose build assistant-to-the-manager` — confirm build succeeds with no errors
- [x] 5.2 Run `docker compose run --rm assistant-to-the-manager cgrs tasks list --format json` — confirm a valid JSON response from production
