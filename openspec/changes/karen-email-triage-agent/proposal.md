## Why

The `bronze.emails` table is populated twice daily by the N8N ingestion pipeline but nothing consumes it — emails sit unprocessed indefinitely. Karen closes this loop: she reads unprocessed emails, classifies each one as a community issue or noise, and creates well-formed CGRS tasks for issues that need society manager attention.

## What Changes

- Add `cgrs_task_id TEXT` and `is_issue BOOLEAN` columns to `bronze.emails` for deduplication and auditability
- New `agents/karen/` following the same structure as `agents/assistant-to-the-manager/`
- Three pi skills: `triage-emails`, `draft-tasks`, `create-tasks`
- `workflow_runner.py` with three pi steps plus a Python-owned DB read/write layer (psycopg)
- Karen service added to `docker-compose.yml`
- `pyproject.toml` workspace updated to include the karen package

## Capabilities

### New Capabilities

- `karen-agent`: Karen container — reads unprocessed emails, classifies them as community issues or noise, drafts task specs, and creates CGRS tasks on the society management board
- `email-triage-workflow`: Three-step deterministic workflow (triage → draft → create) with Python-owned Postgres read/write between steps

### Modified Capabilities

- `bronze-data-layer`: `bronze.emails` gains `cgrs_task_id TEXT` and `is_issue BOOLEAN` columns; `cgrs_task_id` is populated when a task is successfully created, `is_issue` is set after triage
- `docker-stack-orchestration`: Karen service added to `docker-compose.yml`

## Impact

- `db/setup_bronze.sql`: `ADD COLUMN IF NOT EXISTS` for both new columns; migration must be run against the live `cgrs_data` database
- `docker-compose.yml`: new `karen` service, same build-context and env_file pattern as `assistant-to-the-manager`
- `pyproject.toml`: `agents/karen` added to workspace members
- No changes to the N8N workflow, N8N service, or `assistant-to-the-manager` agent
