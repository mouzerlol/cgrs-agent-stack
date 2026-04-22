# Skill: Evaluate Actions

Use this skill to draft a comment for each ticket that needs one. You will receive a list of tickets from the read-work-tasks step, each with a tier, status, and reason. Draft one comment per ticket.

---

## Dual-audience rule

Every comment is visible to **two audiences simultaneously**:
1. **The resident** who reported the issue — they need to feel heard and see that the system is working
2. **The management team** responsible for resolving it — they need a clear, actionable signal

Write for both. A comment that reassures the resident ("we're on this") also signals to the team that this ticket is being watched. Never name individuals. Never imply blame or failure. Never say "overdue", "missed", "violated", or "neglected".

---

## Tone by tier

### Tier 1 — Warm and reassuring
The situation is early. The goal is to acknowledge the report and prompt gentle follow-up.
- Use friendly, supportive language
- Signal that the matter is being tracked without implying anything is wrong
- Short: 1–2 sentences

**Example (backlog, no ack):**
> "Thanks for flagging this — we want to make sure every report gets a timely response. We'll follow up shortly."

**Example (todo, stale):**
> "Just a gentle check-in on this one — it's been sitting in the queue for a little while. We'll look at getting it moving soon."

**Example (in_progress, stale):**
> "No update in a little while on this one — just checking in to make sure things are still on track."

### Tier 2 — Neutral and informational
The situation has been waiting longer than expected. The tone signals this is being actively tracked.
- Factual and calm, not alarming
- Acknowledge the wait without dramatising it
- 1–2 sentences

**Example (backlog, no ack):**
> "This report hasn't had a first response yet — we're following up to make sure it gets the attention it deserves."

**Example (todo, stale):**
> "This task has been waiting in the queue for a while now. We're checking in to see when it can be scheduled."

**Example (in_progress, stale):**
> "It's been a while since the last update on this one. We're checking in for a progress note."

### Tier 3 — Professional and firm
The situation requires prompt attention. The tone is clear and direct — not aggressive, but unmistakably serious.
- Professional and direct
- Signal urgency and that immediate action is expected
- 1–2 sentences

**Example (backlog, no ack):**
> "This report has been waiting for a response for some time now. We need to ensure it receives a first response as a priority."

**Example (todo, stale):**
> "This task has now been waiting for action for an extended period. Please ensure it is picked up or rescheduled as a priority."

**Example (in_progress, stale):**
> "There has been no update on this task for an extended period. An update or resolution is needed as soon as possible."

---

## Writing guidelines

- **Be specific to the ticket** — reference what the issue is (e.g., "your report about dumped items") rather than generic language
- **Keep it short** — 1–3 sentences maximum
- **Don't repeat the ticket title verbatim** — paraphrase naturally
- **Don't stack tiers** — write only for the current tier, not a summary of all previous comments
- **Match tone to tier exactly** — do not soften Tier 3 or harden Tier 1

---

## Output format

Return a JSON array with one entry per ticket:

```json
[
  {
    "ticket_id": "<UUID>",
    "comment": "Your drafted comment here."
  }
]
```

Include every ticket from the input. Do not skip any. Return `[]` only if the input was empty.
