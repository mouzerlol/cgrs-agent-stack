## ADDED Requirements

### Requirement: Base image composition
The base Dockerfile SHALL produce an image based on `node:24-slim` containing: tini (as PID 1 entrypoint), uv (Python package manager), pi coding agent pinned at `@mariozechner/pi-coding-agent@0.67.68` installed globally via npm, and a non-root user `appuser`.

#### Scenario: tini is PID 1
- **WHEN** a container is started from any image derived from the base
- **THEN** tini is the process with PID 1

#### Scenario: pi is globally available
- **WHEN** `pi --version` is run inside the container
- **THEN** it exits 0 and reports version 0.67.68

#### Scenario: uv is available
- **WHEN** `uv --version` is run inside the container
- **THEN** it exits 0

### Requirement: Non-root execution
All processes in the container SHALL run as a non-root user `appuser`.

#### Scenario: Default user is non-root
- **WHEN** `whoami` is run inside a running container
- **THEN** the output is `appuser`, not `root`

### Requirement: Idle container command
The base image CMD SHALL be `["sleep", "infinity"]` so derived containers remain running for `docker exec` invocations.

#### Scenario: Container stays running without a foreground process
- **WHEN** a container is started with no command override
- **THEN** the container remains in running state indefinitely
