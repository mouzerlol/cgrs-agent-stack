## ADDED Requirements

### Requirement: Karen container image
A Docker image `cgrs-karen` SHALL be built from `agents/karen/Dockerfile` using the monorepo root as the build context, following the same pattern as `assistant-to-the-manager`.

#### Scenario: Image builds successfully
- **WHEN** `docker compose build karen` is run from `cgrs-agent-stack/`
- **THEN** the build completes without error and `cgrs-karen` image is available

#### Scenario: Build fails if cgrs-cli source is missing
- **WHEN** `docker compose build` is run without `cgrs-cli` present at the monorepo root
- **THEN** the build exits with a non-zero status

### Requirement: Karen agent pi identity
The agent's `.pi/SYSTEM.md` SHALL define Karen's persona as a methodical, thorough community issue classifier. Her `.pi/settings.json` SHALL configure the model consistent with the agent stack standard.

#### Scenario: System prompt is loaded for all pi steps
- **WHEN** pi is spawned for any step of the Karen workflow
- **THEN** `PI_CODING_AGENT_DIR` points to `agents/karen/.pi/` and the system prompt is loaded

### Requirement: cgrs-cli installed in Karen container
The `cgrs` binary SHALL be available in PATH inside the Karen container, installed from the monorepo `cgrs-cli` package during the Docker build.

#### Scenario: cgrs binary is available at runtime
- **WHEN** a process runs inside the Karen container
- **THEN** `which cgrs` resolves to a binary in PATH

### Requirement: Karen authenticated via CGRS_API_KEY env var
Karen SHALL authenticate against the CGRS API using the `CGRS_API_KEY` environment variable. No config file mount is required.

#### Scenario: Agent can create a task without a config file
- **WHEN** `CGRS_API_KEY` is set in the container environment and no `~/.cgrs/config.toml` is present
- **THEN** `cgrs tasks create --title "test" --format json` returns the created task as JSON

### Requirement: Karen reads from bronze.emails via psycopg
Karen's Python harness SHALL connect to `cgrs_data` using `psycopg[binary]` and the `DB_*` environment variables. The connection is opened once per workflow run and closed on exit.

#### Scenario: DB env vars are required
- **WHEN** `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, or `DB_PASSWORD` is missing
- **THEN** the harness exits 1 with an error message before running any pi step

#### Scenario: No unprocessed emails exits cleanly
- **WHEN** `SELECT * FROM bronze.emails WHERE processed_at IS NULL` returns zero rows
- **THEN** the harness logs "no emails to process" and exits 0

### Requirement: Three pi skills in .pi/skills/cgrs/
Karen SHALL have three skills under `.pi/skills/cgrs/`: `triage-emails`, `draft-tasks`, and `create-tasks`, each containing a `SKILL.md`.

#### Scenario: Skill directory structure
- **WHEN** the Karen container is built
- **THEN** `.pi/skills/cgrs/triage-emails/SKILL.md`, `.pi/skills/cgrs/draft-tasks/SKILL.md`, and `.pi/skills/cgrs/create-tasks/SKILL.md` all exist and are readable
