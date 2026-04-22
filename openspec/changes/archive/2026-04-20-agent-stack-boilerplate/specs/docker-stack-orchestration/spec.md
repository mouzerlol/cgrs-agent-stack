## ADDED Requirements

### Requirement: docker-compose service per agent
`docker-compose.yml` SHALL define one service per agent. Each service SHALL specify: `build.context: .` (project root), the agent-specific Dockerfile path, `env_file` pointing to the agent's `.env`, and `restart: unless-stopped`.

#### Scenario: Agent service uses project root build context
- **WHEN** `docker compose build` is run
- **THEN** each agent service builds using the project root as context so it can access `shared/`

#### Scenario: Each service loads its own env file
- **WHEN** a service starts
- **THEN** environment variables are loaded from `agents/<name>/.env`

### Requirement: Makefile stack lifecycle targets
The Makefile SHALL provide targets: `up` (start all services detached), `down` (stop all services), `build` (build all images), `rebuild` (build with --no-cache), `clean` (down + remove volumes and local images).

#### Scenario: make up starts the stack
- **WHEN** `make up` is run
- **THEN** `docker compose up -d` is executed

#### Scenario: make clean removes all local artifacts
- **WHEN** `make clean` is run
- **THEN** containers are stopped and local images built by compose are removed

### Requirement: Makefile per-agent operation targets
The Makefile SHALL provide targets that accept an `agent=<name>` argument: `run` (exec workflow_runner.py), `shell` (interactive bash), `logs` (follow logs for that service).

#### Scenario: make run triggers a workflow
- **WHEN** `make run agent=assistant-to-the-manager` is run
- **THEN** `docker exec <container> uv run python workflow_runner.py` is executed

#### Scenario: make shell opens interactive session
- **WHEN** `make shell agent=assistant-to-the-manager` is run
- **THEN** an interactive bash session inside the container is opened

### Requirement: .dockerignore limits build context
A `.dockerignore` at the project root SHALL exclude: `.git/`, `docs/`, `openspec/`, `*.md` (root level), per-agent `.env` files, `__pycache__/`, `*.pyc`, and `node_modules/`.

#### Scenario: Build context excludes non-essential files
- **WHEN** a Docker build is triggered
- **THEN** `.git/` and `openspec/` are not sent to the Docker daemon
