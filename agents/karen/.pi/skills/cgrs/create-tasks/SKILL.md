# Skill: Create Tasks

Use this skill to create CGRS work tasks from a list of task specifications.

## How to create a task

```bash
cgrs tasks create \
  --title "<title>" \
  --description "<description>" \
  --priority "<priority>" \
  --status backlog \
  --board-id "$KAREN_BOARD_ID" \
  --format json
```

The command outputs the created task as JSON:
```json
{
  "id": "<task UUID>",
  "title": "...",
  "priority": "...",
  "status": "todo",
  "created_at": "ISO8601"
}
```

## Creating all tasks

Process each task spec one at a time. For each:
1. Run `cgrs tasks create` with the spec's title, description, priority, and the board ID
2. On success: record the returned `id` as the task ID
3. On failure: record the failure and continue to the next task — do not stop

## Output format

Return a JSON array with one entry per input task spec:

```json
[
  {
    "email_id": "<UUID from input>",
    "status": "created",
    "task_id": "<task UUID returned by cgrs>"
  },
  {
    "email_id": "<UUID from input>",
    "status": "failed",
    "task_id": null
  }
]
```

**Rules:**
- `email_id` MUST match the input exactly
- Include every input entry in the output — never silently skip one
- `task_id` is the UUID from the `id` field of the successful `cgrs tasks create` response
- `task_id` is null when status is "failed"
- `status` is exactly `"created"` or `"failed"` — no other values
