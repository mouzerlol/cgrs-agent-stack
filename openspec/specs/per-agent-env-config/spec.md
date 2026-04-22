## ADDED Requirements

### Requirement: Per-agent env file trio
Each agent directory SHALL contain three env-related files: `.env` (gitignored, actual secrets), `.env.example` (committed, all keys with empty values and comments), and `.envrc` (committed, uses `dotenv` directive to load `.env` into the shell via direnv).

#### Scenario: .env is gitignored
- **WHEN** `git status` is run after creating an agent
- **THEN** `agents/<name>/.env` does not appear as a tracked file

#### Scenario: .env.example is committed
- **WHEN** `git status` is run after creating an agent
- **THEN** `agents/<name>/.env.example` is tracked

### Requirement: .envrc uses dotenv directive
The `.envrc` for each agent SHALL use the `dotenv` directive so that `.env` is the single source of truth for both shell (direnv) and docker-compose (`env_file:`).

#### Scenario: Shell picks up env vars via direnv
- **WHEN** a developer cds into `agents/<name>/` with direnv installed
- **THEN** the variables from `.env` are loaded into the shell

#### Scenario: docker-compose reads the same .env
- **WHEN** `docker compose up` is run
- **THEN** the service reads `agents/<name>/.env` via `env_file:` directive

### Requirement: Required env vars documented in .env.example
Each agent's `.env.example` SHALL document all required variables including: MiniMax API credentials, cgrs API key (`CGRS_API_KEY`) for service account authentication, and pi model identifier. The `CGRS_OAUTH_TOKEN` and `CGRS_API_BASE_URL` variables are removed; auth strategy is now confirmed as API key via env var.

#### Scenario: New developer setup
- **WHEN** a developer clones the repo and copies `.env.example` to `.env`
- **THEN** all required variable names are present with inline comments explaining what value is needed

#### Scenario: CGRS_OAUTH_TOKEN is absent
- **WHEN** a developer inspects `.env.example`
- **THEN** `CGRS_OAUTH_TOKEN` does not appear (replaced by `CGRS_API_KEY`)
