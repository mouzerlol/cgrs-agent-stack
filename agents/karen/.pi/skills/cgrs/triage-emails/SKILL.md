# Skill: Triage Emails

Use this skill to classify a batch of emails, determining which ones report community issues that require a society manager's attention.

## Classification rules

An email IS an issue if it reports any of the following:

| Category | Examples |
|---|---|
| `waste_management` | Bin overflow, dumped rubbish, missed collection, illegal dumping |
| `parking` | Blocked access, illegal parking, abandoned vehicle, visitor parking violation |
| `repairs_maintenance` | Building defect, broken shared amenity, safety hazard, pest infestation, water/flood damage, broken lift or gate |
| `tenant_behavior` | Noise complaint, anti-social conduct, lease violation, harassment between residents |
| `dispute` | Neighbor dispute, levy dispute, committee dispute, boundary dispute, complaint about another owner |
| `administrative` | Bylaw query requiring action, AGM matter, insurance claim, levy notice dispute |

An email is NOT an issue if it is:
- Spam, phishing, or marketing
- Personal correspondence unrelated to the property or community
- An automated notification (receipts, order confirmations, newsletters, system alerts)
- Purely informational with no action required from the society manager
- A reply to an issue already being handled (unless it clearly escalates the situation)

## Priority guidelines

| Priority | When |
|---|---|
| `urgent` | Safety hazard, active flooding, fire damage, building access blocked, security breach |
| `high` | Active dispute, broken essential system (lift, entry gate), pest infestation |
| `medium` | Noise complaint, parking violation, maintenance request, tenant behavior issue |
| `low` | General administrative query, low-urgency bylaw question, minor repair |

## Output format

Return a JSON array with **one entry per input email** — both issues and non-issues. Do not omit any email from the output.

```json
[
  {
    "email_id": "<UUID from input>",
    "is_issue": true,
    "category": "repairs_maintenance",
    "summary": "Resident reports broken entry gate on Level 2 car park, cannot access with key fob",
    "suggested_priority": "high"
  },
  {
    "email_id": "<UUID from input>",
    "is_issue": false,
    "category": null,
    "summary": null,
    "suggested_priority": null
  }
]
```

**Rules:**
- `email_id` MUST match the `id` field from the input exactly
- Every email in the input must appear in the output
- `category`, `summary`, and `suggested_priority` are null when `is_issue` is false
- `summary` should be 1–2 sentences describing the specific issue (not the email in general)
