---
name: query-cgrs-db
description: >
  Query the CGRS Postgres databases (cgrs_dev and cgrs_data) from the command
  line using docker exec. Use when you need to inspect bronze/silver/gold data,
  verify ingestion results, or check the web app database — without a local
  psql install.
allowed-tools: "Bash(docker exec:*)"
---

# CGRS Database Query

Postgres runs in the `cgrs-postgres` container (part of the `cgrs-api` stack).
Since `psql` is not installed locally, all queries go through `docker exec`.

## Databases

| Database   | Purpose                          |
|------------|----------------------------------|
| `cgrs_dev` | Web app (API, tasks, users)      |
| `cgrs_data`| Agent data platform (medallion)  |

Credentials: user `cgrs`, password `cgrs_dev_password`.

## Command Pattern

```bash
# One-shot query
docker exec cgrs-postgres psql -U cgrs -d <database> -c "SELECT ..."

# Multi-line / script
docker exec -i cgrs-postgres psql -U cgrs -d <database> <<'SQL'
SELECT ...
FROM ...
WHERE ...
SQL

# Run a SQL file from the host
docker exec -i cgrs-postgres psql -U cgrs -d <database> < path/to/file.sql
```

## Common Queries

```bash
# How many emails ingested, date range
docker exec cgrs-postgres psql -U cgrs -d cgrs_data \
  -c "SELECT COUNT(*), MIN(received_at), MAX(received_at) FROM bronze.emails;"

# Unprocessed email queue
docker exec cgrs-postgres psql -U cgrs -d cgrs_data \
  -c "SELECT COUNT(*) FROM bronze.emails WHERE processed_at IS NULL;"

# Recent rows
docker exec cgrs-postgres psql -U cgrs -d cgrs_data \
  -c "SELECT gmail_message_id, sender_email, subject, ingested_at FROM bronze.emails ORDER BY ingested_at DESC LIMIT 10;"

# Verify idempotency (no dupes)
docker exec cgrs-postgres psql -U cgrs -d cgrs_data \
  -c "SELECT gmail_message_id, COUNT(*) FROM bronze.emails GROUP BY gmail_message_id HAVING COUNT(*) > 1;"

# List schemas in cgrs_data
docker exec cgrs-postgres psql -U cgrs -d cgrs_data -c "\dn"

# Describe a table
docker exec cgrs-postgres psql -U cgrs -d cgrs_data -c "\d bronze.emails"
```

## Shell Alias (optional)

Add to `~/.zshrc` for a shorter prompt:

```bash
alias cgrs-data='docker exec -it cgrs-postgres psql -U cgrs -d cgrs_data'
alias cgrs-dev='docker exec -it cgrs-postgres psql -U cgrs -d cgrs_dev'
```

Then use interactively: `cgrs-data` opens a full psql REPL.

## Prerequisites

- `cgrs-postgres` container must be running (`docker ps | grep cgrs-postgres`)
- Started via `cgrs-api/docker-compose.yml`
