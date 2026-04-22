## 1. Database Setup

- [x] 1.1 Create `cgrs-agent-stack/db/setup_bronze.sql` with idempotent DDL: create `cgrs_data` database, `bronze` schema, and `bronze.emails` table with all columns and constraints
- [x] 1.2 Run `setup_bronze.sql` against `cgrs-postgres` to provision the database locally
- [x] 1.3 Verify table exists: `psql -U cgrs -h localhost -d cgrs_data -c '\d bronze.emails'`

## 2. N8N Service

- [x] 2.1 Create `cgrs-agent-stack/agents/n8n/.env.example` with all required N8N env vars: `N8N_ENCRYPTION_KEY`, `DB_TYPE`, `DB_POSTGRESDB_HOST`, `DB_POSTGRESDB_PORT`, `DB_POSTGRESDB_DATABASE`, `DB_POSTGRESDB_USER`, `DB_POSTGRESDB_PASSWORD`, `DB_POSTGRESDB_SCHEMA`
- [x] 2.2 Create `cgrs-agent-stack/agents/n8n/.env` from `.env.example` with real values (not committed)
- [x] 2.3 Add `n8n` service to `cgrs-agent-stack/docker-compose.yml` using `n8nio/n8n:latest`, `restart: unless-stopped`, env_file pointing at `agents/n8n/.env`, port `5678:5678`
- [x] 2.4 Add comment in `docker-compose.yml` identifying `cgrs-postgres` as an external dependency and referencing `cgrs-api/docker-compose.yml`
- [x] 2.5 Run `docker compose up n8n` and confirm UI loads at `http://localhost:5678`

## 3. Gmail OAuth2 Setup

- [x] 3.1 Create a Google Cloud project (or use existing) and enable the Gmail API
- [x] 3.2 Create OAuth2 credentials (Web application type), add `http://localhost:5678/rest/oauth2-credential/callback` as an authorized redirect URI
- [x] 3.3 In N8N UI, create a Gmail OAuth2 credential using the client ID and secret from step 3.2
- [x] 3.4 Complete the OAuth2 authorization flow to grant N8N access to the Gmail account
- [x] 3.5 Verify the credential works: create a test workflow with a Gmail node, run it, confirm messages are returned

## 4. Ingestion Workflow

- [x] 4.1 In N8N UI, create a new workflow named "Gmail Bronze Ingestion"
- [x] 4.2 Add a Schedule trigger node configured for twice daily (08:00 and 20:00)
- [x] 4.3 Add a Gmail "Get Many Messages" node using the OAuth2 credential, query filter `newer_than:2d`, return all fields
- [x] 4.4 Add a Code or Set node to extract `text/plain` from the message body, falling back to HTML tag-stripped `text/html`
- [x] 4.5 Add a Code node to derive `has_attachments` (true if any non-inline attachments present)
- [x] 4.6 Add a Postgres node with `INSERT INTO bronze.emails (...) VALUES (...) ON CONFLICT (gmail_message_id) DO NOTHING`, mapping all fields
- [x] 4.7 Activate the workflow and confirm it appears as "Active" in the N8N dashboard

## 5. Verification

- [x] 5.1 Trigger the workflow manually with no date filter for the initial bulk load; monitor execution logs in N8N UI
- [x] 5.2 Verify rows are present: `SELECT COUNT(*), MIN(received_at), MAX(received_at) FROM bronze.emails`
- [x] 5.3 Verify all rows have `processed_at = NULL`
- [x] 5.4 Confirm idempotency: trigger the workflow a second time, verify row count does not change and no errors are raised
- [x] 5.5 Restore `newer_than:2d` filter to the Gmail node and confirm the scheduled workflow is active
