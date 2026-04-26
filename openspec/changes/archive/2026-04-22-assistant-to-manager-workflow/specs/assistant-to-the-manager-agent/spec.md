## MODIFIED Requirements

### Requirement: Step 1 — task reading and earmarking
Step 1 SHALL invoke pi with the `cgrs/read-work-tasks` skill and `--tools bash`. The step prompt SHALL instruct the agent to fetch all open tickets on the board using `cgrs tasks list`, then call `cgrs tasks get` for each ticket to retrieve full detail. For each ticket the agent SHALL apply the escalation rules defined in the `manager-escalation-rules` capability, compute the current tier, count existing agent-prod comments, and return only tickets where a new (higher-tier) comment is warranted.

#### Scenario: Step 1 fetches full detail for every open ticket
- **WHEN** step 1 executes
- **THEN** `cgrs tasks get <id>` is called for every ticket returned by `cgrs tasks list --status backlog,todo,in_progress`

#### Scenario: Step 1 output schema
- **WHEN** step 1 completes successfully
- **THEN** the output is a JSON array where each element contains: `ticket_id` (string), `title` (string), `status` (string), `reason_flagged` (string), `tier` (integer: 1, 2, or 3), `tiers_posted` (integer: count of existing agent comments), `days` (integer: age in days per the relevant clock)

#### Scenario: No tickets need action
- **WHEN** step 1 finds no tickets requiring a new comment
- **THEN** it returns an empty JSON array `[]` and the workflow exits 0

### Requirement: Step 2 — action evaluation
Step 2 SHALL invoke pi with the `cgrs/evaluate-actions` skill and `--tools bash`. The step prompt SHALL include the full step 1 JSON output and instruct the agent to draft a comment for each ticket. The drafted comment SHALL reflect the tier, status, and context of the ticket, and SHALL follow the dual-audience tone guidelines.

#### Scenario: Step 2 output schema
- **WHEN** step 2 completes successfully
- **THEN** the output is a JSON array where each element contains: `ticket_id` (string) and `comment` (string, non-empty)

#### Scenario: Empty step 1 input short-circuits
- **WHEN** step 1 returned an empty array
- **THEN** step 2 is skipped and the workflow exits 0

### Requirement: cgrs skills as SKILL.md files
The three skills (`read-work-tasks`, `evaluate-actions`, `write-comments`) SHALL each be a directory under `.pi/skills/cgrs/` containing a `SKILL.md` with complete, actionable instructions. Skills SHALL NOT be stubs — each SHALL contain the actual business rules, CLI commands, and tone guidelines needed for that step to execute correctly without additional context.

#### Scenario: read-work-tasks skill contains escalation rules
- **WHEN** the agent reads the `read-work-tasks` SKILL.md
- **THEN** it has sufficient information to: list tickets, fetch full detail, compute tier, count agent comments, and return the correct output schema — without any external reference

#### Scenario: evaluate-actions skill contains tone guidelines
- **WHEN** the agent reads the `evaluate-actions` SKILL.md
- **THEN** it has sufficient information to draft correctly-toned comments for all three tiers and both statuses, using the dual-audience guidelines
