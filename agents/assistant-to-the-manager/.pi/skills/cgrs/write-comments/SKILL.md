# Skill: Write Comments

Use this skill to post a comment on each ticket in your input list.

## How to post a comment

```bash
cgrs tasks comment <task_id> --body "<comment text>" --format json
```

The command outputs the created comment as JSON:
```json
{
  "id": "<comment UUID>",
  "author_name": "...",
  "content": "...",
  "created_at": "ISO8601"
}
```

## Process

Post one comment at a time. For each ticket in the input:
1. Run the command above with the ticket's `ticket_id` and `comment` text
2. If the command succeeds (exit 0), record `"status": "posted"`
3. If the command fails (non-zero exit), record `"status": "failed"`

## Output format

Return a JSON array with one entry per ticket — include every ticket, whether it succeeded or failed:

```json
[
  {
    "ticket_id": "<UUID>",
    "status": "posted"
  },
  {
    "ticket_id": "<UUID>",
    "status": "failed"
  }
]
```

Never silently skip a ticket.
