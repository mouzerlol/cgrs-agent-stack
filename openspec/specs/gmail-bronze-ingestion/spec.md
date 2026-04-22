## ADDED Requirements

### Requirement: Twice-daily cron trigger
The ingestion workflow SHALL have a cron trigger that fires twice daily (e.g., 08:00 and 20:00 local time).

#### Scenario: Workflow runs on schedule
- **WHEN** the scheduled cron fires
- **THEN** the workflow executes without manual intervention

### Requirement: Gmail query fetches recent messages
The Gmail node SHALL query with `newer_than:2d` to fetch messages from the past 48 hours, providing overlap between runs without requiring cursor state.

#### Scenario: No emails in window
- **WHEN** the Gmail query returns zero messages
- **THEN** the workflow exits without error and nothing is written to Postgres

#### Scenario: Messages within window are fetched
- **WHEN** emails exist newer than 2 days
- **THEN** all of them are returned by the Gmail node for processing

### Requirement: Plain text extraction
For each message the workflow SHALL extract the `text/plain` MIME part. If no `text/plain` part is present, it SHALL strip HTML tags from `text/html` as fallback. The result SHALL be stored as `body_text`.

#### Scenario: Plain text available
- **WHEN** the email has a `text/plain` MIME part
- **THEN** `body_text` is set to the content of that part

#### Scenario: HTML-only email
- **WHEN** the email has only a `text/html` MIME part
- **THEN** `body_text` is set to the HTML with all tags stripped

#### Scenario: Empty body
- **WHEN** the email body is empty or not parseable
- **THEN** `body_text` is stored as an empty string, not NULL

### Requirement: Idempotent insert
Each message SHALL be inserted into `bronze.emails` using `INSERT ... ON CONFLICT (gmail_message_id) DO NOTHING`. The workflow SHALL never update or overwrite an existing row.

#### Scenario: Duplicate message in overlap window
- **WHEN** a message was already ingested in a previous run and appears again in the 48-hour query window
- **THEN** the existing row is unchanged and no error is raised

#### Scenario: New message
- **WHEN** a message's `gmail_message_id` does not exist in `bronze.emails`
- **THEN** a new row is inserted with `processed_at = NULL`

### Requirement: Attachment flag
The workflow SHALL set `has_attachments = true` if the Gmail message has one or more non-inline MIME attachments, otherwise `false`.

#### Scenario: Email with attachment
- **WHEN** the Gmail message contains a PDF or image attachment
- **THEN** the inserted row has `has_attachments = true`

#### Scenario: Email without attachment
- **WHEN** the Gmail message has no attachments
- **THEN** the inserted row has `has_attachments = false`

### Requirement: Initial bulk load via manual trigger
The same workflow SHALL support a one-time manual run for backfilling historical email by temporarily removing or widening the date filter in the Gmail query.

#### Scenario: Manual bulk load run
- **WHEN** the workflow is triggered manually from the N8N UI with no date filter
- **THEN** all accessible Gmail messages are fetched and inserted (duplicates silently skipped)
