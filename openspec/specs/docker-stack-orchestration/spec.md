## MODIFIED Requirements

### Requirement: docker-compose.yml defines all agent stack services
`cgrs-agent-stack/docker-compose.yml` SHALL define all services required to run the agent stack, including `assistant-to-the-manager` and `n8n`. Services requiring external dependencies (e.g., `cgrs-postgres`) SHALL document that dependency in a comment rather than re-declaring it.

#### Scenario: All services start with a single command
- **WHEN** `docker compose up` is run from `cgrs-agent-stack/`
- **THEN** both `assistant-to-the-manager` and `n8n` start successfully

#### Scenario: External Postgres dependency is documented
- **WHEN** reading `docker-compose.yml`
- **THEN** a comment identifies `cgrs-postgres` as an external dependency and references `cgrs-api/docker-compose.yml`
