## ADDED Requirements

### Requirement: Three-step workflow
The `assistant-to-the-manager` agent SHALL implement a three-step workflow: (1) read all cgrs work tasks and earmark those needing attention, (2) evaluate what comments should be made on earmarked tasks, (3) post the comments to the cgrs API.

#### Scenario: Full workflow succeeds
- **WHEN** `workflow_runner.py` is executed
- **THEN** steps 1, 2, and 3 execute in order and the process exits 0

### Requirement: Step 1 — task reading and earmarking
Step 1 SHALL invoke pi with the `cgrs/read-work-tasks` skill and `--tools bash`. The step prompt SHALL instruct the agent to read all open tasks from cgrs.co.nz and return a JSON array of tasks to act on.

#### Scenario: Step 1 output schema
- **WHEN** step 1 completes successfully
- **THEN** the output is a JSON array where each element contains at minimum: `ticket_id` (string), `title` (string), `reason_flagged` (string), `priority` (string: "high" | "medium" | "low")

#### Scenario: No tasks to act on
- **WHEN** step 1 finds no tasks requiring attention
- **THEN** it returns an empty JSON array `[]` and the workflow exits 0 after logging "no tasks to act on"

### Requirement: Step 2 — action evaluation
Step 2 SHALL invoke pi with the `cgrs/evaluate-actions` skill and `--tools bash`. The step prompt SHALL include the full step 1 JSON output and instruct the agent to evaluate what comments should be made.

#### Scenario: Step 2 output schema
- **WHEN** step 2 completes successfully
- **THEN** the output is a JSON array where each element contains: `ticket_id` (string) and `comment` (string, non-empty)

#### Scenario: Empty step 1 input short-circuits
- **WHEN** step 1 returned an empty array
- **THEN** step 2 is skipped and the workflow exits 0

### Requirement: Step 3 — comment posting
Step 3 SHALL invoke pi with the `cgrs/write-comments` skill and `--tools bash`. The step prompt SHALL include the full step 2 JSON output and instruct the agent to post each comment to its respective ticket.

#### Scenario: Step 3 output schema
- **WHEN** step 3 completes successfully
- **THEN** the output is a JSON array where each element contains: `ticket_id` (string) and `status` (string: "posted" | "failed")

#### Scenario: Partial failures are logged but do not halt
- **WHEN** one or more comments fail to post
- **THEN** the failed entries are logged with their `ticket_id` and the workflow exits non-zero

### Requirement: Agent pi identity
The agent's `.pi/SYSTEM.md` SHALL define its persona as an assistant to the manager — proactive, concise, and focused on surfacing missed or stalled work. Its `.pi/settings.json` SHALL configure the MiniMax M2.7 model.

#### Scenario: System prompt is loaded
- **WHEN** pi is spawned for any step of this agent
- **THEN** the `PI_CODING_AGENT_DIR` env var points to the agent's `.pi/` directory and the system prompt is loaded from `SYSTEM.md`

### Requirement: cgrs skills as SKILL.md files
The three skills (`read-work-tasks`, `evaluate-actions`, `write-comments`) SHALL each be a directory under `.pi/skills/cgrs/` containing a `SKILL.md` that describes how to use `cgrs-cli` to perform the relevant API operation. Skills SHALL be stubs referencing `cgrs-cli` commands that will be implemented separately.

#### Scenario: Skill directory structure
- **WHEN** the agent container is built
- **THEN** the path `.pi/skills/cgrs/read-work-tasks/SKILL.md` exists and is readable
