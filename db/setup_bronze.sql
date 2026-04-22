-- Setup script for the cgrs_data database and bronze medallion layer.
-- Idempotent: safe to run multiple times against an already-configured instance.
--
-- Run from the cgrs-api stack root:
--   psql -U cgrs -h localhost -f cgrs-agent-stack/db/setup_bronze.sql

-- Create the data platform database (must be run as a superuser or the cgrs user
-- with CREATEDB privilege; postgres default grants this to the initial user).
SELECT 'CREATE DATABASE cgrs_data'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'cgrs_data')\gexec

-- Switch to cgrs_data for all remaining DDL.
\connect cgrs_data

-- Bronze schema: raw ingested data, unfiltered.
CREATE SCHEMA IF NOT EXISTS bronze;

-- N8N internal schema: workflow state, credentials, execution history.
CREATE SCHEMA IF NOT EXISTS n8n;

-- Bronze email table: one row per Gmail message.
-- processed_at = NULL means the email has not yet been read by an agent.
CREATE TABLE IF NOT EXISTS bronze.emails (
    id                UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    gmail_message_id  TEXT        UNIQUE NOT NULL,
    gmail_thread_id   TEXT,
    received_at       TIMESTAMPTZ NOT NULL,
    sender_email      TEXT        NOT NULL,
    sender_name       TEXT,
    subject           TEXT,
    body_text         TEXT,
    labels            TEXT[],
    has_attachments   BOOLEAN     NOT NULL DEFAULT false,
    ingested_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at      TIMESTAMPTZ
);

-- Karen agent columns: set after triage and task creation.
ALTER TABLE bronze.emails ADD COLUMN IF NOT EXISTS is_issue     BOOLEAN;
ALTER TABLE bronze.emails ADD COLUMN IF NOT EXISTS cgrs_task_id TEXT;

-- Index for the agent's unprocessed email queue query.
CREATE INDEX IF NOT EXISTS idx_bronze_emails_unprocessed
    ON bronze.emails (received_at)
    WHERE processed_at IS NULL;
