## ADDED Requirements

### Requirement: cgrs-cli installed in agent container
The `assistant-to-the-manager` container image SHALL have the `cgrs` binary available in PATH, installed from the local monorepo `cgrs-cli` package during the Docker build.

#### Scenario: cgrs binary is available at runtime
- **WHEN** a process runs inside the `assistant-to-the-manager` container
- **THEN** `which cgrs` resolves to a binary in PATH

#### Scenario: Build fails if cgrs-cli source is missing
- **WHEN** `docker compose build` is run without `cgrs-cli` present at the expected monorepo path
- **THEN** the build exits with a non-zero status (no silent failure)

### Requirement: cgrs-cli authenticated via CGRS_API_KEY env var
The agent container SHALL authenticate against the CGRS API using the `CGRS_API_KEY` environment variable. No config file mount is required.

#### Scenario: Agent can list tasks without a config file
- **WHEN** `CGRS_API_KEY` is set in the container environment and no `~/.cgrs/config.toml` is present
- **THEN** `cgrs tasks list --format json` returns a successful response

#### Scenario: Agent can post a comment
- **WHEN** `CGRS_API_KEY` is set in the container environment
- **THEN** `cgrs tasks comment <task_id> --body "test" --format json` returns the created comment as JSON

### Requirement: Docker build context is the monorepo root
The `docker-compose.yml` build context for `assistant-to-the-manager` SHALL be the monorepo root (`..` relative to `cgrs-agent-stack`), allowing the Dockerfile to reference sibling packages.

#### Scenario: cgrs-cli source is accessible during build
- **WHEN** `docker compose build` is run from `cgrs-agent-stack/`
- **THEN** the Dockerfile can bind-mount `cgrs-cli` at the path `cgrs-cli` relative to the build context

### Requirement: Monorepo root .dockerignore limits build context size
A `.dockerignore` file at the monorepo root SHALL exclude irrelevant directories from the Docker build context to prevent slow builds.

#### Scenario: Build context excludes unrelated repos
- **WHEN** `docker compose build` is run
- **THEN** `cgrs-api`, `cgrs-frontend`, `cgrs-iac`, and `.venv` directories are not sent to the Docker daemon
