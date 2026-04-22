.PHONY: up down build rebuild clean run shell logs

# ── Stack lifecycle ──────────────────────────────────────────────────────────

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

rebuild:
	docker compose build --no-cache

clean:
	docker compose down --volumes --rmi local

# ── Per-agent operations (usage: make run agent=assistant-to-the-manager) ────

run:
	@test -n "$(agent)" || (echo "Usage: make run agent=<name>" && exit 1)
	docker exec $(agent) uv run python workflow_runner.py

shell:
	@test -n "$(agent)" || (echo "Usage: make shell agent=<name>" && exit 1)
	docker exec -it $(agent) /bin/bash

logs:
	@test -n "$(agent)" || (echo "Usage: make logs agent=<name>" && exit 1)
	docker compose logs -f $(agent)
