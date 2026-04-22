## ADDED Requirements

### Requirement: N8N container in agent stack compose
The `cgrs-agent-stack/docker-compose.yml` SHALL include an `n8n` service using the `n8nio/n8n:latest` image with `restart: unless-stopped`.

#### Scenario: N8N starts with the stack
- **WHEN** `docker compose up` is run from `cgrs-agent-stack/`
- **THEN** the `n8n` container starts and its UI is accessible at `http://localhost:5678`

### Requirement: N8N uses Postgres for its own state
The N8N service SHALL be configured with `DB_TYPE=postgresdb` pointing at `cgrs-postgres` via `host.docker.internal:5432`, using the `cgrs_data` database and an `n8n` schema.

#### Scenario: N8N workflow state persists across restarts
- **WHEN** the `n8n` container is stopped and restarted
- **THEN** all configured workflows, credentials, and execution history are still present

### Requirement: N8N encryption key configured
The N8N service SHALL have `N8N_ENCRYPTION_KEY` set via `.env` to encrypt stored credentials (including Gmail OAuth tokens).

#### Scenario: Credentials survive restart
- **WHEN** the `n8n` container restarts
- **THEN** stored Gmail OAuth credentials remain valid and usable without re-authorization

### Requirement: N8N environment config in per-agent .env
N8N connection and encryption settings SHALL be stored in `agents/n8n/.env` following the existing per-agent env config pattern. An `agents/n8n/.env.example` SHALL be committed with all required keys and placeholder values.

#### Scenario: .env.example documents required variables
- **WHEN** a new developer clones the repo
- **THEN** `agents/n8n/.env.example` exists and lists every env var required to start the N8N service
