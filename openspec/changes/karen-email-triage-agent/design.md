## Context

The agent stack already has one agent (`assistant-to-the-manager`) that follows a three-step pi-RPC pattern: a Python harness sequences discrete reasoning steps, each running a fresh `pi --mode rpc --no-session` subprocess and validating JSON output before passing it to the next step. The `bronze.emails` table (in `cgrs_data`) accumulates emails from N8N twice daily and exposes a `processed_at` column as the consumption flag. Karen is the second agent, and the first to read from this table.

## Goals / Non-Goals

**Goals:**
- Consume `bronze.emails` (unprocessed rows) and create CGRS tasks for community issues
- Follow the established pi-RPC three-step pattern exactly
- Provide auditability: which emails became tasks, which were noise
- Be fully idempotent: re-running on the same batch never creates duplicate tasks
- Use CGRS board `00000000-0000-0000-0000-000000000002` for all created tasks

**Non-Goals:**
- Email filtering by label or sender before ingestion (handled by N8N or future change)
- Silver/gold layer processing of emails
- Webhook or real-time processing (scheduled batch is sufficient)
- Attaching email attachments to tasks
- Routing issues to different boards based on category
- Reverting or closing tasks if the source email is deleted

## Decisions

### D1: Python-owned database access

**Decision:** The Python harness directly connects to `cgrs_data` via `psycopg` to read `bronze.emails` and write `processed_at`, `is_issue`, and `cgrs_task_id`. Pi processes are not given database access.

**Rationale:** Reading/writing DB rows is deterministic and requires no judgment — using an LLM subprocess for this would add latency, cost, and failure surface for no benefit. The pi steps own reasoning; Python owns I/O.

**Alternative considered:** Pi step 1 uses `--tools bash` with `psql` to query the DB. Rejected: psql needs to be installed in the container, the query is deterministic, and we'd be parsing DB output inside a skill — unnecessarily complex.

### D2: Explicit `is_issue` flag returned for all emails in step 1

**Decision:** Step 1 returns a classification for every email in the batch (`is_issue: true/false`), not just the issues. Python uses this to mark non-issues processed immediately.

**Rationale:** Subtraction (inferring non-issues by comparing batch IDs to step 1 output IDs) is fragile — if the LLM drops an ID or hallucinates one, emails can get stuck in the queue or incorrectly processed. An explicit flag per row is unambiguous.

**Alternative considered:** Return only issues from step 1, infer non-issues by ID subtraction. Rejected: too fragile, harder to debug.

### D3: `cgrs_task_id` column for idempotency

**Decision:** A `cgrs_task_id TEXT` column is added to `bronze.emails` and populated after a task is successfully created. On retry, if `cgrs_task_id IS NOT NULL`, that row is skipped.

**Rationale:** CGRS tasks have no deduplication key tied to email identity. Without this column, a crash between task creation and `processed_at` being set would create duplicate tasks on the next run. Storing the task ID makes the harness crash-safe.

**Alternative considered:** Accept duplicate tasks as a rare edge case. Rejected: once the system is scheduled and running autonomously, crashes become non-negligible.

### D4: `is_issue BOOLEAN` column for auditability

**Decision:** `is_issue` is set to `true` for emails that became tasks, `false` for emails classified as noise. It is set by Python, not pi.

**Rationale:** Allows querying "how many emails were actionable this week" separately from "how many were processed". Also useful for auditing classification quality.

### D5: Three-step workflow with Python between steps 1 and 2

**Decision:** Python reads the step 1 output, marks non-issues processed, short-circuits if no issues remain, then passes only the issues to step 2.

**Rationale:** Avoids sending non-issue emails to the more expensive drafting step. Also ensures step 2 and step 3 only handle confirmed issues, simplifying their prompts and schemas.

### D6: Board ID via environment variable

**Decision:** `KAREN_BOARD_ID=00000000-0000-0000-0000-000000000002` is an env var injected into the harness and embedded in the step 3 prompt. The skill documents the env var but does not hardcode the ID.

**Rationale:** Makes the board configurable without editing skill files — useful for testing against a different board or if the board ID changes.

### D7: psycopg[binary] for the DB connection

**Decision:** `psycopg[binary]>=3.1` is Karen's only new Python dependency. It is added to Karen's `pyproject.toml` and the workspace `uv.lock`.

**Rationale:** psycopg 3 is the modern Postgres driver; `[binary]` avoids native compilation in the Docker build. The shared `cgrs-pi-rpc` library is not modified.

## Risks / Trade-offs

**Crash between step 3 success and mark** → Mitigation: `cgrs_task_id IS NOT NULL` guard prevents re-creation on the next run. Only tasks created in a crashed run with a missing `cgrs_task_id` could slip through — extremely rare.

**Classification accuracy** → The quality of step 1 depends on the `triage-emails` SKILL.md prompt quality. Mitigation: the `is_issue` and `category` fields are stored, so misclassifications are auditable. Skill can be refined independently of the harness code.

**Batch of 20 may include very long emails** → A single large `body_text` could push the step 1 prompt toward context limits. Mitigation: truncate `body_text` to 2000 characters in the Python harness before passing to pi. Log truncations.

**Step 2 task quality** → The `draft-tasks` skill controls how well-formed the resulting tasks are. Poor task titles/descriptions reduce the value of the system. Mitigation: the skill encodes CGRS task conventions and the harness validates the schema — but content quality is a prompt engineering concern, not a runtime one.

## Migration Plan

1. Run `ALTER TABLE` migration against live `cgrs_data`:
   ```sql
   ALTER TABLE bronze.emails
     ADD COLUMN IF NOT EXISTS cgrs_task_id TEXT,
     ADD COLUMN IF NOT EXISTS is_issue BOOLEAN;
   ```
2. Update `db/setup_bronze.sql` to include these columns for future fresh installs
3. Build and start the `karen` container: `docker compose build karen && docker compose up -d karen`
4. Run manually to verify: `make run agent=karen`
5. If rollback needed: `docker compose stop karen` — existing `bronze.emails` rows are unaffected

## Open Questions

None — all decisions above were settled during the explore phase.
