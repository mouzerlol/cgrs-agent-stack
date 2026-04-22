## Why

The CGRS agent ecosystem needs a data ingestion layer so agents can act on external signals beyond the CGRS task API. Gmail is the first signal source: email content should be available in a shared data store where agents can read it, act on it, and mark it consumed — without re-reading the same email twice.

## What Changes

- Add N8N (community edition) as a new service in the agent stack Docker Compose
- Create a `cgrs_data` database on the existing `cgrs-postgres` instance with a `bronze` schema
- Implement a twice-daily N8N workflow that fetches all Gmail messages, strips to plain text, and inserts into `bronze.emails` with deduplication
- Provide an initial bulk-load path (manual N8N workflow trigger) to backfill existing email history

## Capabilities

### New Capabilities

- `n8n-service`: N8N container wired into the agent stack compose, connecting to `cgrs-postgres` for both its own workflow state and email data
- `gmail-bronze-ingestion`: N8N workflow that authenticates with Gmail via OAuth2, polls twice daily, extracts plain text, and upserts into `bronze.emails`
- `bronze-data-layer`: `cgrs_data` Postgres database with `bronze` schema, `bronze.emails` table, and `processed_at` flag for agent consumption tracking

### Modified Capabilities

- `docker-stack-orchestration`: N8N service added to `docker-compose.yml`; no existing service behavioral changes

## Impact

- **cgrs-postgres**: New `cgrs_data` database and `bronze` schema created alongside existing `cgrs_dev` — no changes to existing web app data
- **docker-compose.yml**: One new service (`n8n`) added; existing services unchanged
- **Agents**: `bronze.emails` becomes the canonical unread email queue — any agent that processes email reads from this table and sets `processed_at`
- **Dependencies**: `n8nio/n8n` Docker image; Gmail OAuth2 credentials (Google Cloud Console, manual one-time setup)
- **Not in scope**: Email filtering by label, HTML body preservation, image/attachment storage, silver or gold layer, the email-to-task agent itself
