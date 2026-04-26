## Context

The `assistant-to-the-manager` agent has a functioning three-step pi workflow harness, a built Docker container, and cgrs-cli wired in. Its three skills (`read-work-tasks`, `evaluate-actions`, `write-comments`) are stubs with generic placeholder text — no real business rules, no manager identification, no deduplication. The agent cannot be run in production without this work.

The board is at `cgrs.co.nz` (Coronation Gardens body corporate). Tasks flow through `backlog → todo → in_progress → review → done → closed`. The agent watches only the first three statuses. Comments are public — visible to both the society manager (Noemad Anderpants, `a8f6c3b4-168b-43eb-b97c-1b21137027ec`) and the resident who reported the issue. The agent service account posts as `author_name = "agent-prod"` (`ad89f10e-e24c-4a40-90ea-c6315299b651`).

## Goals / Non-Goals

**Goals:**
- Define concrete escalation rules per ticket status (backlog, todo, in_progress)
- Give the agent a way to identify the society manager and detect its own prior comments
- Ensure the agent posts at most one comment per escalation tier per ticket, forever
- Write comments that serve both the resident reporter (reassurance, updates) and the society manager (actionable nudge), with tone escalating from warm to firm as issues age

**Non-Goals:**
- Scheduling (launchd / cron setup is a separate change)
- Email or push notifications
- Changes to Docker infrastructure or cgrs-cli
- Handling `review`, `done`, or `closed` status tickets
- Multi-board support (single board hardcoded for now)

## Decisions

### 1. Fetch full ticket detail for every open ticket in step 1

**Decision:** Step 1 calls `cgrs tasks list --status backlog,todo,in_progress --board-id <id>` then `cgrs tasks get <id>` for each ticket.

**Why:** The summary from `tasks list` omits `created_at` (needed for backlog age) and comment authors (needed for manager-ack and deduplication checks). Full detail is required for every ticket anyway. Using `--stale` as a pre-filter would miss the backlog acknowledgment rule, which triggers on age-since-created regardless of inactivity.

**Alternative considered:** Pre-filter with `--stale` to reduce API calls. Rejected because it conflates two different clocks (last_activity_at vs created_at) and the board is small enough that N+1 calls are not a concern.

### 2. Tier is determined in step 1, comment text is drafted in step 2

**Decision:** Step 1 outputs a structured array including `tier` (1, 2, or 3), `days_open` (integer), and `reason`. Step 2 receives this and drafts the comment text.

**Why:** Keeps concerns separate. Step 1 is rule application (deterministic, calculable); step 2 is language generation (LLM judgment). Passing `tier` explicitly prevents step 2 from re-deriving it and potentially disagreeing.

### 3. Deduplication by counting agent-prod comments

**Decision:** The agent counts how many comments on the ticket have `author_name == "agent-prod"`. This count equals the number of tiers already posted (since comments are posted in order, one per tier). The agent only posts if `current_tier > tiers_already_posted`.

**Why:** Embedding a tier tag in comment text would be ugly (visible to residents). Parsing comment content to infer tier is fragile. Counting is simple, deterministic, and requires no changes to comment format.

**Assumption:** The agent always posts tiers in order (1 → 2 → 3) and never skips. This holds because the tier thresholds are cumulative — if Tier 2 is reached, Tier 1 threshold has already been passed.

**Edge case:** If the board is manually cleaned (agent comments deleted), the count resets and the agent will re-post from Tier 1. This is acceptable.

### 4. Manager identified by author_id, not author_name

**Decision:** The skill hardcodes Noemad's `author_id` (`a8f6c3b4-168b-43eb-b97c-1b21137027ec`) and checks `comment.author_id` when looking for manager acknowledgment.

**Why:** `author_name` is a display name that can change. `author_id` is stable. This matters most for the backlog rule: if Noemad comments on a backlog ticket, the agent must stop flagging it regardless of name format.

### 5. SLA ages calculated from `created_at` for backlog, `last_activity_at` for todo/in_progress

**Decision:**
- **Backlog**: age = days since `ticket.created_at`. Reason: the 24h acknowledgment SLA runs from when the ticket was filed, not from the last touch.
- **Todo / In Progress**: age = days since `last_activity_at`. Reason: any activity (comment, status change) resets the SLA — we're measuring inactivity, not ticket age.

### 6. Dual-audience comment language with warm-to-firm escalation

**Decision:** Comments address both audiences in a single message. Tier 1 is warm and reassuring; Tier 2 is neutral and informational; Tier 3 is professional and firm. The agent never names the society manager in comments or implies blame.

**Why:** Comments are public. The resident needs to feel heard; the manager needs to feel nudged, not called out. Firmness escalates naturally — what reads as "urgent reassurance" to a resident reads as "this is getting uncomfortable" to the manager.

## Risks / Trade-offs

**Step 1 makes N+1 API calls** → Board is small; this is fine now. If the board grows to hundreds of tickets, step 1 will become slow. Mitigation: add a summary-level pre-filter in step 1 to skip tickets where `comments` count in the summary already equals 3 (all tiers posted) — cheap early-out without a full fetch.

**LLM may miscount agent-prod comments or misread author_name** → The skill gives explicit bash commands to extract comment counts by author. The structured step 1 output (with `tiers_posted` field) removes any ambiguity for step 2. Mitigation: the step 1 output schema includes `tiers_posted` as a validated integer field.

**First-run surge** → The board currently has tickets 10–16 days stale. The first run will post Tier 3 comments on most open tickets simultaneously. This is accepted as a one-time catch-up event.

**Manager name drift** → If the service account display name changes from "agent-prod", deduplication breaks. Mitigation: deduplication uses `author_id` (`ad89f10e-e24c-4a40-90ea-c6315299b651`) not `author_name`.

## Open Questions

None — all design decisions have been resolved in the exploration session.
