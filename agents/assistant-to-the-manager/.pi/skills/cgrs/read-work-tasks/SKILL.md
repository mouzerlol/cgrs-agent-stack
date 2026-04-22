# Skill: Read Work Tasks

Use this skill to fetch every open ticket on the board, evaluate each one against the escalation rules, and return a list of tickets that need a new comment posted.

---

## Step 1 — Fetch all open tickets

```bash
cgrs tasks list --status backlog,todo,in_progress --board-id 00000000-0000-0000-0000-000000000002 --format json
```

This returns a summary array. For **every** ticket in the result, fetch full detail:

```bash
cgrs tasks get <ticket_id> --format json
```

The full detail includes: `id`, `title`, `status`, `created_at`, `comments` (array with `author_id`, `created_at`), `activity` (array), `last_activity_at` is derived from the summary — use the `last_activity_at` value from the list output for todo/in_progress age calculations.

---

## Step 2 — Apply escalation rules per ticket

### Constants

| Constant | Value |
|----------|-------|
| Board ID | `00000000-0000-0000-0000-000000000002` |
| Society manager author_id | `a8f6c3b4-168b-43eb-b97c-1b21137027ec` |
| Agent (you) author_id | `ad89f10e-e24c-4a40-90ea-c6315299b651` |
| Today's date | Use `date -u +%Y-%m-%d` to get current UTC date |

### For each ticket, determine: `days`, `tier`, `tiers_posted`, `skip`

#### BACKLOG tickets

1. **Compute age**: `days = (today - ticket.created_at date part)`
2. **Check manager ack**: look through `comments` for any entry where `author_id == "a8f6c3b4-168b-43eb-b97c-1b21137027ec"`. If found → **skip this ticket** (acknowledged).
3. **Compute tier** (only if not skipped):
   - `days` 1–3 → `tier = 1`
   - `days` 4–7 → `tier = 2`
   - `days` > 7 → `tier = 3`
   - `days` < 1 → **skip** (SLA not yet breached)
4. **Count agent comments** (`tiers_posted`): count entries in `comments` where `author_id == "ad89f10e-e24c-4a40-90ea-c6315299b651"`
5. **Dedup check**: if `tiers_posted >= tier` → **skip** (already posted at this tier or higher)
6. **reason_flagged**: `"backlog_no_ack"`

#### TODO tickets

1. **Compute staleness**: `days = (today - last_activity_at date part)` (use value from list output)
2. **Compute tier**:
   - `days` 2–4 → `tier = 1`
   - `days` 5–7 → `tier = 2`
   - `days` > 7 → `tier = 3`
   - `days` < 2 → **skip**
3. **Count agent comments** and apply dedup check (same as backlog)
4. **reason_flagged**: `"todo_stale"`

#### IN_PROGRESS tickets

1. **Compute staleness**: `days = (today - last_activity_at date part)` (use value from list output)
2. **Compute tier**:
   - `days` 7–10 → `tier = 1`
   - `days` 11–14 → `tier = 2`
   - `days` > 14 → `tier = 3`
   - `days` < 7 → **skip**
3. **Count agent comments** and apply dedup check (same as backlog)
4. **reason_flagged**: `"in_progress_stale"`

---

## Step 3 — Return output

Return a JSON array containing only tickets that need a new comment (not skipped). If nothing needs a comment, return `[]`.

```json
[
  {
    "ticket_id": "<UUID>",
    "title": "Short title of the ticket",
    "status": "backlog | todo | in_progress",
    "reason_flagged": "backlog_no_ack | todo_stale | in_progress_stale",
    "tier": 1,
    "tiers_posted": 0,
    "days": 3
  }
]
```

### Field definitions

| Field | Type | Description |
|-------|------|-------------|
| `ticket_id` | string | Ticket UUID |
| `title` | string | Ticket title |
| `status` | string | `backlog`, `todo`, or `in_progress` |
| `reason_flagged` | string | One of: `backlog_no_ack`, `todo_stale`, `in_progress_stale` |
| `tier` | integer | 1, 2, or 3 |
| `tiers_posted` | integer | Count of existing agent-prod comments on this ticket |
| `days` | integer | Age in days (from `created_at` for backlog; from `last_activity_at` for todo/in_progress) |

Return `[]` if no tickets need action. Do not include tickets that were skipped.
