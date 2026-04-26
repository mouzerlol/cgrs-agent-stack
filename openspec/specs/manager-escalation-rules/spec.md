## ADDED Requirements

### Requirement: Board and status scope
The agent SHALL watch exactly one board (`00000000-0000-0000-0000-000000000002`) and SHALL only act on tickets with status `backlog`, `todo`, or `in_progress`. Tickets with status `review`, `done`, or `closed` SHALL be ignored entirely.

#### Scenario: Ignored statuses produce no comments
- **WHEN** a ticket has status `review`, `done`, or `closed`
- **THEN** the agent takes no action on that ticket regardless of age

### Requirement: Backlog SLA — manager acknowledgment within 24 hours
Every ticket entering `backlog` status SHALL receive a comment from the society manager (identified by `author_id = "a8f6c3b4-168b-43eb-b97c-1b21137027ec"`) within 24 hours of `ticket.created_at`. The agent SHALL track this SLA using `created_at` (not `last_activity_at`) because the acknowledgment obligation starts when the ticket is filed.

If the manager has posted at least one comment (any `author_id` match), the ticket SHALL be considered acknowledged and no further backlog-rule comments SHALL be posted.

#### Scenario: Backlog ticket age is measured from created_at
- **WHEN** a ticket has status `backlog`
- **THEN** the agent computes `days_open = (now - ticket.created_at).days`

#### Scenario: Manager acknowledged — no action
- **WHEN** a backlog ticket has at least one comment with `author_id == "a8f6c3b4-168b-43eb-b97c-1b21137027ec"`
- **THEN** the agent skips the ticket (acknowledged)

### Requirement: Todo SLA — pickup within 2 days
A ticket in `todo` status SHALL be picked up (transition to `in_progress` or receive meaningful activity) within 2 days. The agent SHALL measure staleness from `last_activity_at`, which resets on any comment or status change.

#### Scenario: Todo staleness measured from last_activity_at
- **WHEN** a ticket has status `todo`
- **THEN** the agent computes `days_stale = (now - ticket.last_activity_at).days`

### Requirement: In-progress SLA — update within 7 days
A ticket in `in_progress` status SHALL receive a meaningful update (comment or status change) within 7 days. The agent SHALL measure staleness from `last_activity_at`.

#### Scenario: In-progress staleness measured from last_activity_at
- **WHEN** a ticket has status `in_progress`
- **THEN** the agent computes `days_stale = (now - ticket.last_activity_at).days`

### Requirement: Three escalation tiers per status
Each status has three tiers triggered by age thresholds. Tiers are cumulative — reaching Tier 2 implies Tier 1 threshold has already been passed.

| Status | Tier 1 | Tier 2 | Tier 3 |
|--------|--------|--------|--------|
| backlog (no manager ack) | 1–3 days | 4–7 days | 7+ days |
| todo (stale) | 2–4 days | 5–7 days | 7+ days |
| in_progress (stale) | 7–10 days | 11–14 days | 14+ days |

Tier 1 comments SHALL be warm and reassuring. Tier 2 SHALL be neutral and informational. Tier 3 SHALL be professional and firm.

#### Scenario: Tier 1 — backlog, 1–3 days no manager ack
- **WHEN** a backlog ticket has `days_open` between 1 and 3 (inclusive) and no manager comment
- **THEN** the agent assigns `tier = 1`

#### Scenario: Tier 2 — backlog, 4–7 days no manager ack
- **WHEN** a backlog ticket has `days_open` between 4 and 7 (inclusive) and no manager comment
- **THEN** the agent assigns `tier = 2`

#### Scenario: Tier 3 — backlog, 7+ days no manager ack
- **WHEN** a backlog ticket has `days_open > 7` and no manager comment
- **THEN** the agent assigns `tier = 3`

#### Scenario: Tier 1 — todo, 2–4 days stale
- **WHEN** a todo ticket has `days_stale` between 2 and 4 (inclusive)
- **THEN** the agent assigns `tier = 1`

#### Scenario: Tier 1 — in_progress, 7–10 days stale
- **WHEN** an in_progress ticket has `days_stale` between 7 and 10 (inclusive)
- **THEN** the agent assigns `tier = 1`

### Requirement: One comment per tier, per ticket, forever
The agent SHALL post at most one comment per escalation tier per ticket. The agent identifies its own past comments by `author_id = "ad89f10e-e24c-4a40-90ea-c6315299b651"`. The count of existing agent comments equals the number of tiers already posted. The agent SHALL only post a new comment if `current_tier > count_of_agent_comments`.

#### Scenario: No prior agent comments — post tier 1
- **WHEN** the ticket has 0 comments with `author_id == "ad89f10e-e24c-4a40-90ea-c6315299b651"` and current tier is 1
- **THEN** the agent posts a Tier 1 comment

#### Scenario: One prior agent comment — post tier 2 only if escalating
- **WHEN** the ticket has 1 comment with `author_id == "ad89f10e-e24c-4a40-90ea-c6315299b651"` and current tier is 2
- **THEN** the agent posts a Tier 2 comment

#### Scenario: Already at current tier — skip
- **WHEN** count of agent comments >= current tier
- **THEN** the agent skips the ticket (already posted at this tier or higher)

#### Scenario: All three tiers posted — never comment again
- **WHEN** the ticket has 3 or more comments with `author_id == "ad89f10e-e24c-4a40-90ea-c6315299b651"`
- **THEN** the agent takes no further action on this ticket

### Requirement: Dual-audience comment language
All agent comments SHALL be readable by both the resident who reported the issue and the society manager. Comments SHALL NOT name the society manager or imply blame. Comments SHALL acknowledge the resident's report implicitly and signal that the matter is receiving attention.

#### Scenario: Tier 1 comment is warm and reassuring
- **WHEN** the agent drafts a Tier 1 comment
- **THEN** the comment uses warm, supportive language that reassures the resident and gently prompts the manager — never uses words like "overdue", "violation", or "failure"

#### Scenario: Tier 3 comment is professional and firm
- **WHEN** the agent drafts a Tier 3 comment
- **THEN** the comment uses professional language that clearly signals urgency and the need for immediate attention, without being aggressive or accusatory
