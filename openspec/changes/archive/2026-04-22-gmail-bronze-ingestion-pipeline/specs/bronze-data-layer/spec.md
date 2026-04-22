## ADDED Requirements

### Requirement: cgrs_data database on existing Postgres instance
A `cgrs_data` database SHALL exist on the `cgrs-postgres` instance alongside `cgrs_dev`. It SHALL be created via a one-time SQL migration script committed to the repo.

#### Scenario: Database exists after setup
- **WHEN** the setup SQL script is run against `cgrs-postgres`
- **THEN** `\l` in psql shows `cgrs_data` as an available database

#### Scenario: cgrs_dev is unaffected
- **WHEN** `cgrs_data` is created
- **THEN** the `cgrs_dev` database and all its tables remain unchanged

### Requirement: bronze schema
The `cgrs_data` database SHALL contain a `bronze` schema. The `public` schema SHALL NOT be used for agent data.

#### Scenario: Schema exists
- **WHEN** connected to `cgrs_data`
- **THEN** `\dn` shows the `bronze` schema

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

#### Scenario: Table created by migration
- **WHEN** the setup SQL script is run
- **THEN** `\d bronze.emails` shows all columns with correct types and constraints

#### Scenario: Deduplication enforced at DB level
- **WHEN** an INSERT is attempted with a `gmail_message_id` that already exists
- **THEN** the INSERT fails with a unique constraint violation (or is silently ignored via ON CONFLICT DO NOTHING)

### Requirement: processed_at as the agent consumption flag
`processed_at` SHALL be NULL for emails not yet read by any agent, and set to a TIMESTAMPTZ when an agent marks the email as consumed. No other column or table is used to track agent consumption state.

#### Scenario: Unprocessed email queue
- **WHEN** an agent queries for emails to process
- **THEN** `SELECT * FROM bronze.emails WHERE processed_at IS NULL ORDER BY received_at` returns all unread emails

#### Scenario: Agent marks email consumed
- **WHEN** an agent finishes processing a row
- **THEN** `UPDATE bronze.emails SET processed_at = NOW() WHERE id = ?` is executed and subsequent queries for unprocessed emails exclude that row

### Requirement: Setup SQL script committed to repo
A SQL script at `cgrs-agent-stack/db/setup_bronze.sql` SHALL contain all DDL needed to create `cgrs_data`, the `bronze` schema, and `bronze.emails`. It SHALL be idempotent (`CREATE DATABASE IF NOT EXISTS`, `CREATE SCHEMA IF NOT EXISTS`, `CREATE TABLE IF NOT EXISTS`).

#### Scenario: Script is safe to re-run
- **WHEN** `setup_bronze.sql` is run a second time against an already-configured instance
- **THEN** it completes without error and the existing data is unchanged
