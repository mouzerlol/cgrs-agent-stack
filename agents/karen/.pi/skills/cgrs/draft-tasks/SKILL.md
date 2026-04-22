# Skill: Draft Tasks

Use this skill to convert classified community issues into well-formed CGRS task specifications, ready to be created on the work management board.

## Task title conventions

- **Maximum 120 characters**
- **Action-oriented**: start with a noun that describes the issue type, not a verb
  - Good: "Noise complaint — repeated late-night disturbances, Unit 14"
  - Good: "Parking violation — abandoned vehicle blocking resident bay, Level B1"
  - Bad: "Handle noise issue" (too vague)
  - Bad: "There is a problem with the entry gate" (too wordy)
- **Include location** if mentioned in the email
- **Include unit/lot number** if mentioned

## Description structure

Write the description in three parts:

1. **What happened** — 1–2 sentences describing the specific issue as reported
2. **Source** — who reported it and how (use `sender_name` and `sender_email` from the input if present)
3. **Suggested action** — 1 sentence on what the manager should do (investigate, contact resident, arrange inspection, etc.)

Example:
```
Resident reports repeated loud music and noise from Unit 15 between 11pm and 2am on multiple nights this week.

Reported via email by Jane Smith (jane.smith@example.com).

Recommended action: contact the resident of Unit 15 and remind them of the body corporate noise bylaws.
```

If `sender_name` is null or empty, use just the email address: "Reported via email by jane.smith@example.com."

## Priority mapping

Use the `suggested_priority` from triage as your starting point, but apply judgment:

| Use this priority | When |
|---|---|
| `urgent` | Safety hazard, emergency, blocked essential access |
| `high` | Active dispute, broken essential system, pest infestation |
| `medium` | Maintenance requests, noise/parking complaints, tenant behavior |
| `low` | Administrative queries, low-urgency matters |

## Output format

Return a JSON array with one entry per input issue:

```json
[
  {
    "email_id": "<UUID from input>",
    "title": "Noise complaint — late-night disturbances from Unit 15",
    "description": "Resident of Unit 14 reports repeated loud music...\n\nReported via email.\n\nRecommended action: contact Unit 15 resident.",
    "priority": "medium"
  }
]
```

**Rules:**
- `email_id` MUST match the input exactly
- `title` must be ≤120 characters
- `description` must be non-empty
- `priority` must be one of: `urgent`, `high`, `medium`, `low`
- Do not invent details not present in the original summary
