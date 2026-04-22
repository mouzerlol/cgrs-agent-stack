## MODIFIED Requirements

### Requirement: Required env vars documented in .env.example
Each agent's `.env.example` SHALL document all required variables including: MiniMax API credentials, cgrs API key (`CGRS_API_KEY`) for service account authentication, and pi model identifier. The `CGRS_OAUTH_TOKEN` and `CGRS_API_BASE_URL` variables are removed; auth strategy is now confirmed as API key via env var.

#### Scenario: New developer setup
- **WHEN** a developer clones the repo and copies `.env.example` to `.env`
- **THEN** all required variable names are present with inline comments explaining what value is needed

#### Scenario: CGRS_OAUTH_TOKEN is absent
- **WHEN** a developer inspects `.env.example`
- **THEN** `CGRS_OAUTH_TOKEN` does not appear (replaced by `CGRS_API_KEY`)
