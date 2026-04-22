## Why

The `assistant-to-the-manager` agent exists but its skills are stubs — it has no real rules for when to act, no ability to identify the society manager, and no deduplication logic, making it unusable in production. This change replaces the placeholder skills with concrete business rules, escalation logic, and dual-audience comment language so the agent can run twice daily and genuinely support the society manager and reassure residents.

## What Changes

- Rewrite the `cgrs/read-work-tasks` skill to fetch full ticket detail for every open ticket on the board, apply status-specific SLA rules, determine escalation tier, and check for existing agent comments — returning only tickets that need a new (higher-tier) comment
- Rewrite the `cgrs/evaluate-actions` skill to draft comments appropriate to each tier and audience: warm for early stages, professional and firm as issues age, always readable by both the resident reporter and the society manager
- Update the `cgrs/write-comments` skill to reflect the actual `cgrs tasks comment` CLI syntax (already correct, minor cleanup)
- Update `agents/assistant-to-the-manager/.pi/SYSTEM.md` to reflect the escalation model and dual-audience awareness
- Update `workflow_runner.py` step prompts and JSON schemas to carry tier metadata from step 1 through to step 2

## Capabilities

### New Capabilities

- `manager-escalation-rules`: The business rules governing when the agent acts on each ticket status (backlog/todo/in_progress), what SLA thresholds trigger each escalation tier, how the agent identifies the society manager by author_id, and how it detects its own prior comments to enforce one-comment-per-tier deduplication

### Modified Capabilities

- `assistant-to-the-manager-agent`: The agent's three-step workflow is retained but the skill content, step prompts, and output schemas change substantially to carry tier information and enforce the new rules

## Impact

- **`agents/assistant-to-the-manager/.pi/skills/cgrs/read-work-tasks/SKILL.md`**: Full rewrite — now instructs the agent to call `cgrs tasks list` then `cgrs tasks get` for each ticket, reason about SLA ages, and determine escalation tiers
- **`agents/assistant-to-the-manager/.pi/skills/cgrs/evaluate-actions/SKILL.md`**: Full rewrite — tier-aware comment drafting with dual-audience tone guidelines
- **`agents/assistant-to-the-manager/.pi/skills/cgrs/write-comments/SKILL.md`**: Minor cleanup
- **`agents/assistant-to-the-manager/.pi/SYSTEM.md`**: Updated persona to reflect escalation awareness and collaborative tone
- **`agents/assistant-to-the-manager/workflow_runner.py`**: Step 1 and Step 2 schemas updated to include `tier` field; step prompts updated
- **No new Python dependencies, no Docker changes, no database changes**
