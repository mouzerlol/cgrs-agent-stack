## MODIFIED Requirements

### Requirement: docker-compose.yml defines all agent stack services
`cgrs-agent-stack/docker-compose.yml` SHALL define all services required to run the agent stack, including `assistant-to-the-manager`, `n8n`, and `karen`. Services requiring external dependencies (e.g., `cgrs-postgres`) SHALL document that dependency in a comment rather than re-declaring it.

#### Scenario: All services start with a single command
- **WHEN** `docker compose up` is run from `cgrs-agent-stack/`
- **THEN** `assistant-to-the-manager`, `n8n`, and `karen` all start successfully

#### Scenario: External Postgres dependency is documented
- **WHEN** reading `docker-compose.yml`
- **THEN** a comment identifies `cgrs-postgres` as an external dependency and references `cgrs-api/docker-compose.yml`

#### Scenario: Karen service uses env_file
- **WHEN** the `karen` service is defined in `docker-compose.yml`
- **THEN** it references `agents/karen/.env` via `env_file`, following the same pattern as `assistant-to-the-manager`
