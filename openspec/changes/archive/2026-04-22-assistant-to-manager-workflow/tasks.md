## 1. Agent Identity

- [x] 1.1 Rewrite `agents/assistant-to-the-manager/.pi/SYSTEM.md` to reflect the escalation model: the agent watches backlog/todo/in_progress tickets, escalates through three tiers from warm to firm, writes for a dual audience (resident reporter + society manager), and never names or blames the manager in comments

## 2. Read-Work-Tasks Skill

- [x] 2.1 Rewrite `agents/assistant-to-the-manager/.pi/skills/cgrs/read-work-tasks/SKILL.md` with the complete fetch-and-analyze loop:
  - List all open tickets: `cgrs tasks list --status backlog,todo,in_progress --board-id 00000000-0000-0000-0000-000000000002 --format json`
  - For each ticket: `cgrs tasks get <id> --format json`
  - Apply per-status SLA rules (backlog: age from `created_at`; todo/in_progress: age from `last_activity_at`)
  - Manager identification: `author_id == "a8f6c3b4-168b-43eb-b97c-1b21137027ec"` (skip backlog ticket if manager has commented)
  - Agent dedup: count comments where `author_id == "ad89f10e-e24c-4a40-90ea-c6315299b651"` — only include ticket if `current_tier > count`
  - Tier thresholds: backlog (1–3d T1, 4–7d T2, 7+d T3), todo (2–4d T1, 5–7d T2, 7+d T3), in_progress (7–10d T1, 11–14d T2, 14+d T3)
- [x] 2.2 Specify the exact output schema in the skill: JSON array with `ticket_id`, `title`, `status`, `reason_flagged`, `tier` (1/2/3), `tiers_posted` (int), `days` (int)

## 3. Evaluate-Actions Skill

- [x] 3.1 Rewrite `agents/assistant-to-the-manager/.pi/skills/cgrs/evaluate-actions/SKILL.md` with tier-based tone guidelines and concrete example comments for each tier/status combination:
  - Tier 1 (warm): reassuring, "we've received your report", gentle nudge
  - Tier 2 (neutral): matter-of-fact follow-up, signals the matter is being escalated internally
  - Tier 3 (firm): professional urgency, clear that immediate attention is required
- [x] 3.2 Include the dual-audience rule in the skill: comments must be readable by both the resident reporter and the society manager; never name the manager; never use language implying blame or failure

## 4. Write-Comments Skill

- [x] 4.1 Update `agents/assistant-to-the-manager/.pi/skills/cgrs/write-comments/SKILL.md` to confirm the correct CLI syntax (`cgrs tasks comment <task_id> --body "<text>" --format json`) and output schema — no functional change needed, just a cleanup pass to remove placeholder language

## 5. Workflow Runner

- [x] 5.1 Update `STEP1_SCHEMA` in `workflow_runner.py` to require `ticket_id`, `title`, `status`, `reason_flagged`, `tier` (integer, enum 1/2/3), `tiers_posted` (integer, min 0), `days` (integer, min 0)
- [x] 5.2 Update the step 1 prompt in `workflow_runner.py` to instruct the agent to use the `cgrs/read-work-tasks` skill, fetch full ticket detail for every open ticket, apply escalation rules, and return the updated JSON schema
- [x] 5.3 Update the step 2 prompt in `workflow_runner.py` to pass the full step 1 JSON (including tier and days) and instruct the agent to draft a comment for each ticket using the tier to determine tone

## 6. Verification

- [x] 6.1 Build the container: `docker compose build assistant-to-the-manager` — confirm it succeeds with no errors
- [x] 6.2 Run the workflow manually: `docker compose run --rm assistant-to-the-manager uv run python workflow_runner.py` — confirm it exits 0 and logs show the expected steps
- [x] 6.3 Check the CGRS board at cgrs.co.nz — confirm that comments have appeared on the expected tickets with the correct tier tone (warm/neutral/firm based on age)
- [x] 6.4 Run the workflow a second time immediately — confirm it exits 0 and logs show "no_tasks_to_act_on" or that all tickets were skipped (deduplication working)
