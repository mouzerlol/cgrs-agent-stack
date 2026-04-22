## ADDED Requirements

### Requirement: Python pre-step fetches a bounded batch
Before any pi step, the Python harness SHALL query `bronze.emails WHERE processed_at IS NULL ORDER BY received_at LIMIT 20` and exit 0 if the result is empty.

#### Scenario: Empty queue exits cleanly
- **WHEN** all emails in `bronze.emails` have `processed_at IS NOT NULL`
- **THEN** the harness logs "no emails to process" and exits 0 without spawning any pi process

#### Scenario: Batch is capped at 20
- **WHEN** more than 20 unprocessed emails exist
- **THEN** only 20 are fetched; the remainder are left for the next run

#### Scenario: body_text is truncated before being sent to pi
- **WHEN** an email's `body_text` exceeds 2000 characters
- **THEN** the harness truncates it to 2000 characters before including it in the step 1 prompt

### Requirement: Step 1 — triage-emails
Step 1 SHALL invoke pi with the `cgrs/triage-emails` skill and no tool flags. The prompt SHALL include the full batch of emails and instruct the agent to classify each one.

#### Scenario: Step 1 output schema — all emails classified
- **WHEN** step 1 completes successfully
- **THEN** the output is a JSON array with one entry per input email, each containing: `email_id` (string, matching `bronze.emails.id`), `is_issue` (boolean), `category` (string or null), `summary` (string or null), `suggested_priority` (string: "urgent" | "high" | "medium" | "low" | null)

#### Scenario: Non-issue emails classified
- **WHEN** an email is spam, marketing, personal correspondence, an automated notification, or otherwise not actionable by a society manager
- **THEN** its entry has `is_issue: false` and `category: null`

#### Scenario: Issue categories
- **WHEN** an email reports a community issue
- **THEN** `category` is one of: `waste_management`, `parking`, `repairs_maintenance`, `tenant_behavior`, `dispute`, `administrative`

### Requirement: Python mid-step marks non-issues processed
After step 1, the Python harness SHALL immediately update non-issue emails in the database and short-circuit if no issues remain.

#### Scenario: Non-issues marked processed
- **WHEN** step 1 returns entries with `is_issue: false`
- **THEN** the harness executes `UPDATE bronze.emails SET is_issue=false, processed_at=NOW() WHERE id IN (...)`

#### Scenario: No-issue short-circuit
- **WHEN** step 1 returns no entries with `is_issue: true`
- **THEN** the harness logs "no issues found" and exits 0 after marking all non-issues

### Requirement: Step 2 — draft-tasks
Step 2 SHALL invoke pi with the `cgrs/draft-tasks` skill and no tool flags. The prompt SHALL include only the issue entries from step 1.

#### Scenario: Step 2 output schema
- **WHEN** step 2 completes successfully
- **THEN** the output is a JSON array where each element contains: `email_id` (string), `title` (string, non-empty, ≤120 chars), `description` (string, non-empty), `priority` (string: "urgent" | "high" | "medium" | "low")

#### Scenario: Step 2 is a pure reasoning step
- **WHEN** step 2 is invoked
- **THEN** pi is not given `--tools` flags; no external commands are executed during this step

### Requirement: Step 3 — create-tasks
Step 3 SHALL invoke pi with the `cgrs/create-tasks` skill and `--tools bash`. The prompt SHALL include the step 2 task specs and the board ID from `KAREN_BOARD_ID`.

#### Scenario: Task created with correct board
- **WHEN** step 3 creates a task
- **THEN** `cgrs tasks create` is called with `--board-id` equal to the value of `KAREN_BOARD_ID`

#### Scenario: Step 3 output schema
- **WHEN** step 3 completes successfully
- **THEN** the output is a JSON array where each element contains: `email_id` (string), `status` (string: "created" | "failed"), `task_id` (string UUID, present when status is "created")

#### Scenario: Partial failures do not halt the step
- **WHEN** one or more task creations fail
- **THEN** all emails are attempted; failed entries appear in the output with `status: "failed"`

### Requirement: Python post-step marks issues processed
After step 3, the Python harness SHALL update `bronze.emails` for successfully created tasks and exit non-zero if any failures occurred.

#### Scenario: Successful tasks marked processed
- **WHEN** step 3 returns an entry with `status: "created"`
- **THEN** `UPDATE bronze.emails SET cgrs_task_id=<task_id>, is_issue=true, processed_at=NOW() WHERE id=<email_id>`

#### Scenario: Failed tasks left unprocessed
- **WHEN** step 3 returns an entry with `status: "failed"`
- **THEN** the corresponding `bronze.emails` row is NOT updated (stays unprocessed for retry)

#### Scenario: Any failure causes non-zero exit
- **WHEN** one or more step 3 entries have `status: "failed"`
- **THEN** the harness logs each failed `email_id` and exits 1

### Requirement: cgrs_task_id guard prevents duplicate tasks
Before passing an email to step 1, the harness SHALL exclude any email where `cgrs_task_id IS NOT NULL`, even if `processed_at IS NULL`.

#### Scenario: Partially-processed batch on retry
- **WHEN** the harness previously crashed after creating some tasks but before setting `processed_at`
- **THEN** emails with a non-null `cgrs_task_id` are excluded from the fetch query and no duplicate tasks are created
