## 1. Database Migration

- [x] 1.1 Add `ADD COLUMN IF NOT EXISTS cgrs_task_id TEXT` and `ADD COLUMN IF NOT EXISTS is_issue BOOLEAN` to `db/setup_bronze.sql`
- [x] 1.2 Run the migration against the live `cgrs_data` database: `docker exec -i cgrs-postgres psql -U cgrs -d cgrs_data < db/setup_bronze.sql`
- [x] 1.3 Verify new columns exist: `docker exec cgrs-postgres psql -U cgrs -d cgrs_data -c "\d bronze.emails"` — confirm `cgrs_task_id` and `is_issue` appear

## 2. Agent Package Scaffold

- [x] 2.1 Create `agents/karen/pyproject.toml` with package name `karen`, dependencies `cgrs-pi-rpc` (workspace) and `psycopg[binary]>=3.1`
- [x] 2.2 Add `agents/karen` to the `members` list in the root `pyproject.toml` workspace
- [x] 2.3 Run `uv sync` from the repo root to update `uv.lock`
- [x] 2.4 Create `agents/karen/.env.example` with all required env vars: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `CGRS_API_URL`, `CGRS_TENANT_ID`, `CGRS_API_KEY`, `KAREN_BOARD_ID`, `KAREN_BATCH_SIZE`
- [x] 2.5 Create `agents/karen/.env` from `.env.example` with real values (not committed)

## 3. Pi Identity

- [x] 3.1 Create `agents/karen/.pi/SYSTEM.md` defining Karen's persona: methodical community issue classifier, focused on surfacing actionable issues for the society manager, never creates tasks for noise or personal correspondence
- [x] 3.2 Create `agents/karen/.pi/settings.json` with model config matching the agent stack standard (copy from `assistant-to-the-manager` and keep model setting)

## 4. Skills

- [x] 4.1 Create `agents/karen/.pi/skills/cgrs/triage-emails/SKILL.md` — how to classify emails: issue categories (`waste_management`, `parking`, `repairs_maintenance`, `tenant_behavior`, `dispute`, `administrative`), what is NOT an issue (spam, marketing, personal, automated notifications, FYIs), and the required output JSON schema
- [x] 4.2 Create `agents/karen/.pi/skills/cgrs/draft-tasks/SKILL.md` — how to write well-formed CGRS tasks: title conventions (≤120 chars, action-oriented), description structure (context + what happened + what action is needed), priority mapping from category/severity
- [x] 4.3 Create `agents/karen/.pi/skills/cgrs/create-tasks/SKILL.md` — how to use `cgrs tasks create --title "..." --description "..." --priority "..." --board-id $KAREN_BOARD_ID --format json` and the required output JSON schema

## 5. Workflow Runner

- [x] 5.1 Create `agents/karen/workflow_runner.py` with Python pre-step: open psycopg connection from `DB_*` env vars, query `bronze.emails WHERE processed_at IS NULL AND cgrs_task_id IS NULL ORDER BY received_at LIMIT $KAREN_BATCH_SIZE`, exit 0 if empty; truncate `body_text` to 2000 chars before passing to pi
- [x] 5.2 Implement step 1 (`triage-emails`): invoke `run_step` with skill flag, parse and validate JSON output against step 1 schema (`[{email_id, is_issue, category, summary, suggested_priority}]`), verify all batch email IDs are present in the response
- [x] 5.3 Implement Python mid-step: UPDATE non-issues (`SET is_issue=false, processed_at=NOW()`), short-circuit with exit 0 if no issues remain
- [x] 5.4 Implement step 2 (`draft-tasks`): invoke `run_step` with no tools, passing only issue entries; parse and validate JSON output against step 2 schema (`[{email_id, title, description, priority}]`)
- [x] 5.5 Implement step 3 (`create-tasks`): invoke `run_step` with `--tools bash`, embedding `KAREN_BOARD_ID` in the prompt; parse and validate JSON output against step 3 schema (`[{email_id, status, task_id}]`)
- [x] 5.6 Implement Python post-step: for each `status: "created"` entry, `UPDATE SET cgrs_task_id=<task_id>, is_issue=true, processed_at=NOW()`; log and count failures; exit 1 if any failures

## 6. Dockerfile and Docker Compose

- [x] 6.1 Create `agents/karen/Dockerfile` copying the `assistant-to-the-manager` Dockerfile exactly, substituting `karen` for `assistant-to-the-manager` in all paths and the `PI_CODING_AGENT_DIR` env var
- [x] 6.2 Add `karen` service to `docker-compose.yml` with `build.context: ..`, `build.dockerfile: cgrs-agent-stack/agents/karen/Dockerfile`, `image: cgrs-karen`, `container_name: karen`, `env_file: agents/karen/.env`, `restart: unless-stopped`
- [x] 6.3 Run `docker compose build karen` and confirm the build completes without error
- [x] 6.4 Run `docker compose up -d karen` and confirm the container starts

## 7. Verification

- [x] 7.1 Run `make run agent=karen` and confirm it exits 0 (or finds the one unprocessed email and processes it)
- [x] 7.2 Verify `bronze.emails` row is updated: `SELECT id, subject, is_issue, cgrs_task_id, processed_at FROM bronze.emails ORDER BY received_at DESC LIMIT 5`
- [x] 7.3 If `is_issue=true`, verify the task appears in CGRS: `cgrs tasks list --board-id 00000000-0000-0000-0000-000000000001 --format json` (email was non-issue — no task expected)
- [x] 7.4 Verify idempotency: run `make run agent=karen` a second time — confirm no new tasks are created and no errors are raised (batch should be empty)
