## Context

The cgrs-agent-stack runs on Docker Compose and currently has one agent (`assistant-to-the-manager`) that calls `cgrs-postgres` indirectly via the CGRS API. There is no shared agent-accessible data store and no external data ingestion.

The existing `cgrs-postgres` container (`container_name: cgrs-postgres`, port `5432:5432`, user `cgrs`, password `cgrs_dev_password`) is already running as part of the `cgrs-api` stack and is reachable from any Docker container on the same host via `host.docker.internal:5432`.

## Goals / Non-Goals

**Goals:**
- Stand up N8N as a Docker service in the agent stack
- Create a `cgrs_data` database with a `bronze` schema on the existing Postgres instance
- Implement a Gmail ingestion workflow that runs twice daily, strips email to plain text, and deduplicates by `gmail_message_id`
- Provide a `processed_at` flag in `bronze.emails` for agent consumption tracking
- Support a one-time bulk backfill via manual workflow trigger

**Non-Goals:**
- Email filtering, label-based routing, or any exclusion logic
- HTML body preservation or image/attachment storage
- Silver or gold medallion layers
- The email-to-CGRS-task agent itself
- Webhook/push-based Gmail delivery
- Production hardening (TLS, secrets management, separate DB users)

## Decisions

### D1: Use existing cgrs-postgres, new database

**Decision:** Create `cgrs_data` as a new Postgres database on the existing `cgrs-postgres` instance rather than adding a new Postgres container.

**Rationale:** The instance is already running and maintained. A new database provides full isolation from `cgrs_dev` (the web app data) without adding infrastructure. Agents and N8N connect to `cgrs_data`; the API continues to use `cgrs_dev` — they share only the Postgres process.

**Alternative considered:** New dedicated Postgres container in agent stack compose. Rejected: unnecessary duplication of infrastructure for a local dev environment.

### D2: Schemas (not separate databases) for medallion layers

**Decision:** Use Postgres schemas (`bronze`, `silver`, `gold`) within `cgrs_data` rather than separate Postgres databases per layer.

**Rationale:** SQL-native promotion between layers (`INSERT INTO silver.emails SELECT ... FROM bronze.emails`) is only possible within the same database. Cross-database operations in Postgres require foreign data wrappers, which add significant complexity. Schemas give logical isolation with full join capability.

**Alternative considered:** Three separate Postgres databases. Rejected: makes layer-to-layer transformation application-code-level rather than SQL-level.

### D3: N8N connects via host.docker.internal

**Decision:** N8N uses `host.docker.internal:5432` to reach `cgrs-postgres` rather than joining the `cgrs-api_default` Docker network.

**Rationale:** The Postgres port is already exposed on the host. Joining an external Docker network requires knowing and maintaining the exact network name, which is fragile across environments. `host.docker.internal` works reliably on Mac with Docker Desktop for local dev.

**Alternative considered:** Declare `cgrs-api_default` as an external network in agent-stack compose. Deferred to production hardening — appropriate when the host port should no longer be exposed.

### D4: N8N uses the same Postgres instance for its own state

**Decision:** N8N's internal workflow/credential storage is pointed at `cgrs_data` under an `n8n` schema.

**Rationale:** Avoids adding a second database service. N8N supports `DB_TYPE=postgresdb` with a configurable schema. The `n8n` schema stays cleanly separated from `bronze`/`silver`/`gold`.

### D5: Idempotency via ON CONFLICT DO NOTHING

**Decision:** The N8N Postgres insert uses `INSERT ... ON CONFLICT (gmail_message_id) DO NOTHING`.

**Rationale:** No cursor or last-sync-timestamp state needs to be maintained. The Gmail node queries `newer_than:2d` on every run (48-hour overlap), and the unique constraint on `gmail_message_id` silently discards duplicates. This makes every run fully idempotent and the initial bulk load identical to a regular run (just with a wider or absent date filter).

### D6: Strip to plain text at ingest time

**Decision:** N8N extracts `text/plain` from the Gmail message multipart body and stores only that. No HTML, no sanitized HTML.

**Rationale:** The consuming agent (email-to-task, out of scope here) only needs readable text. Plain text is safe by default — no XSS surface, no parser dependency. The Gmail node returns `text/plain` directly when available; fallback is to strip HTML tags via N8N's built-in string manipulation.

## Risks / Trade-offs

**Gmail OAuth2 token expiry** → N8N handles token refresh automatically using the stored refresh token. Risk: if the N8N container is offline when a token expires and the refresh window is missed, re-authorization is manual. Mitigation: `restart: unless-stopped` in compose keeps N8N running.

**host.docker.internal on Linux** → This hostname is only automatically available on Docker Desktop (Mac/Windows). On Linux Docker Engine it requires `--add-host=host.docker.internal:host-gateway`. Mitigation: document the Linux workaround; not a concern for current local dev environment.

**N8N credential storage** → Gmail OAuth tokens are stored in N8N's Postgres-backed credential store. In dev this is acceptable. Mitigation for production: mount N8N encryption key as a secret and back up the `n8n` schema.

**Initial bulk load volume** → Gmail accounts may contain thousands of emails. N8N processes them sequentially in a loop; a large backfill may take hours. Mitigation: the workflow is safe to interrupt and restart — idempotency means no duplicates are created.

## Migration Plan

1. Create `cgrs_data` database and `bronze` schema on `cgrs-postgres` (SQL, run once)
2. Create `bronze.emails` table
3. Add N8N service to `cgrs-agent-stack/docker-compose.yml`
4. `docker compose up n8n` — access UI at `localhost:5678`
5. Configure Gmail OAuth2 credential in N8N UI (one-time manual step)
6. Build and activate the ingestion workflow in N8N UI
7. Trigger a manual run with no date filter for initial bulk load
8. Verify rows appear in `bronze.emails`
9. Activate the twice-daily cron schedule

**Rollback:** Stop N8N container, drop `cgrs_data` database. No changes to `cgrs_dev` or existing services.

## Open Questions

- Should `cgrs_data` use the same `cgrs` Postgres user as the web app, or a dedicated `agents` user? (Fine for dev; matters for production least-privilege.)
- Will the email-to-task agent run on the same twice-daily schedule as ingestion, or on a separate trigger?
