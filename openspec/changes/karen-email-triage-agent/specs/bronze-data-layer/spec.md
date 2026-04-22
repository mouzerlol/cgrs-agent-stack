## MODIFIED Requirements

### Requirement: bronze.emails table
The `bronze.emails` table SHALL be created with the following columns:

| Column | Type | Constraints |
|---|---|---|
| `id` | UUID | PRIMARY KEY, DEFAULT gen_random_uuid() |
| `gmail_message_id` | TEXT | UNIQUE NOT NULL |
| `gmail_thread_id` | TEXT | |
| `received_at` | TIMESTAMPTZ | NOT NULL |
| `sender_email` | TEXT | NOT NULL |
| `sender_name` | TEXT | |
| `subject` | TEXT | |
| `body_text` | TEXT | |
| `labels` | TEXT[] | |
| `has_attachments` | BOOLEAN | DEFAULT false |
| `ingested_at` | TIMESTAMPTZ | DEFAULT NOW() |
| `processed_at` | TIMESTAMPTZ | |
| `cgrs_task_id` | TEXT | |
| `is_issue` | BOOLEAN | |

#### Scenario: Table created by migration
- **WHEN** the setup SQL script is run
- **THEN** `\d bronze.emails` shows all columns including `cgrs_task_id` and `is_issue`

#### Scenario: Deduplication enforced at DB level
- **WHEN** an INSERT is attempted with a `gmail_message_id` that already exists
- **THEN** the INSERT fails with a unique constraint violation (or is silently ignored via ON CONFLICT DO NOTHING)

#### Scenario: cgrs_task_id populated after task creation
- **WHEN** Karen successfully creates a CGRS task from an email
- **THEN** `UPDATE bronze.emails SET cgrs_task_id = <task_uuid> WHERE id = <email_id>` is executed

#### Scenario: is_issue reflects triage classification
- **WHEN** Karen completes step 1 triage for an email
- **THEN** `is_issue` is set to `true` for community issues and `false` for noise/non-actionable emails

### Requirement: Setup SQL script committed to repo
A SQL script at `cgrs-agent-stack/db/setup_bronze.sql` SHALL contain all DDL needed to create `cgrs_data`, the `bronze` schema, and `bronze.emails` including `cgrs_task_id` and `is_issue`. It SHALL be idempotent (`CREATE DATABASE IF NOT EXISTS`, `CREATE SCHEMA IF NOT EXISTS`, `CREATE TABLE IF NOT EXISTS`, `ADD COLUMN IF NOT EXISTS`).

#### Scenario: Script is safe to re-run against an existing table
- **WHEN** `setup_bronze.sql` is run against an instance that already has `bronze.emails` without the new columns
- **THEN** the `ADD COLUMN IF NOT EXISTS` statements add the columns without error and existing data is unchanged

#### Scenario: Script is safe to re-run against a fully up-to-date instance
- **WHEN** `setup_bronze.sql` is run a second time against an already fully-configured instance
- **THEN** it completes without error and all data remains unchanged
