import json
import logging
import subprocess
import sys
import time
from datetime import datetime, timezone

import jsonschema

from cgrs_pi_rpc import StepError, StepTimeoutError, extract_text, run_step

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)

SKILL_BASE = "/workspace/agents/assistant-to-the-manager/.pi/skills"
FALLBACK_MODELS = ["google/gemini-2.5-flash"]

BOARD_ID = "00000000-0000-0000-0000-000000000002"
MANAGER_AUTHOR_ID = "a8f6c3b4-168b-43eb-b97c-1b21137027ec"
AGENT_AUTHOR_ID = "ad89f10e-e24c-4a40-90ea-c6315299b651"

STEP2_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["ticket_id", "comment"],
        "properties": {
            "ticket_id": {"type": "string"},
            "comment": {"type": "string", "minLength": 1},
        },
    },
}

STEP3_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["ticket_id", "status"],
        "properties": {
            "ticket_id": {"type": "string"},
            "status": {"type": "string", "enum": ["posted", "failed"]},
        },
    },
}


# ── Ticket analysis (pure Python, no LLM) ───────────────────────────────────

def _cgrs(*args) -> list | dict:
    result = subprocess.run(
        ["cgrs", *args, "--format", "json"],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def _days_since(iso_str: str) -> int:
    dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - dt).days


def _tier_backlog(days: int) -> int | None:
    if days > 7:
        return 3
    if days >= 4:
        return 2
    if days >= 1:
        return 1
    return None


def _tier_todo(days: int) -> int | None:
    if days > 7:
        return 3
    if days >= 5:
        return 2
    if days >= 2:
        return 1
    return None


def _tier_in_progress(days: int) -> int | None:
    if days > 14:
        return 3
    if days >= 11:
        return 2
    if days >= 7:
        return 1
    return None


def analyze_tickets() -> list[dict]:
    """
    Fetches every open ticket on the board, applies escalation rules, and
    returns only tickets that need a new comment (current tier > tiers posted).
    Pure Python — no LLM involved.
    """
    summaries = _cgrs("tasks", "list",
                      "--status", "backlog,todo,in_progress",
                      "--board-id", BOARD_ID)

    flagged = []
    for summary in summaries:
        ticket_id = summary["id"]
        status = summary["status"]
        last_activity_at = summary.get("last_activity_at") or ""

        full = _cgrs("tasks", "get", ticket_id)
        comments = full.get("comments") or []

        if status == "backlog":
            if any(c.get("author_id") == MANAGER_AUTHOR_ID for c in comments):
                log.debug("ticket=%s skip=manager_acked", ticket_id)
                continue
            days = _days_since(full.get("created_at", ""))
            tier = _tier_backlog(days)
            reason = "backlog_no_ack"

        elif status == "todo":
            days = _days_since(last_activity_at) if last_activity_at else 0
            tier = _tier_todo(days)
            reason = "todo_stale"

        elif status == "in_progress":
            days = _days_since(last_activity_at) if last_activity_at else 0
            tier = _tier_in_progress(days)
            reason = "in_progress_stale"

        else:
            continue

        if tier is None:
            log.debug("ticket=%s skip=sla_not_breached days=%d", ticket_id, days)
            continue

        tiers_posted = sum(1 for c in comments if c.get("author_id") == AGENT_AUTHOR_ID)
        if tiers_posted >= tier:
            log.debug("ticket=%s skip=already_at_tier tier=%d tiers_posted=%d", ticket_id, tier, tiers_posted)
            continue

        flagged.append({
            "ticket_id": ticket_id,
            "title": summary.get("title", ""),
            "status": status,
            "reason_flagged": reason,
            "tier": tier,
            "tiers_posted": tiers_posted,
            "days": days,
        })

    return flagged


# ── LLM steps ────────────────────────────────────────────────────────────────

def run_step_logged(name: str, prompt: str, pi_flags: list[str], timeout: int = 180) -> str:
    start = time.monotonic()
    log.info("step=%s status=starting", name)
    try:
        event = run_step(prompt, pi_flags=pi_flags, timeout=timeout, fallback_models=FALLBACK_MODELS)
        text = extract_text(event)
        elapsed = time.monotonic() - start
        log.info("step=%s status=success elapsed=%.1fs", name, elapsed)
        return text
    except (StepError, StepTimeoutError) as exc:
        elapsed = time.monotonic() - start
        log.error("step=%s status=failed elapsed=%.1fs error=%s", name, elapsed, exc)
        raise


def validate(data: list, schema: dict, step_name: str) -> None:
    try:
        jsonschema.validate(data, schema)
    except jsonschema.ValidationError as exc:
        raise ValueError(f"Step {step_name} output failed validation: {exc.message}") from exc


def parse_json(text: str, step_name: str) -> list:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
    if not text:
        return []
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Step {step_name} did not return valid JSON: {exc}") from exc


def main() -> int:
    # ── Step 1: Analyze tickets (Python — no LLM) ────────────────────────────
    log.info("step=analyze-tickets status=starting")
    start = time.monotonic()
    try:
        flagged_tasks = analyze_tickets()
    except subprocess.CalledProcessError as exc:
        log.error("step=analyze-tickets status=failed error=%s", exc.stderr.strip())
        return 1
    except Exception as exc:
        log.error("step=analyze-tickets status=failed error=%s", exc)
        return 1

    elapsed = time.monotonic() - start
    log.info("step=analyze-tickets status=success elapsed=%.1fs flagged_count=%d", elapsed, len(flagged_tasks))

    if not flagged_tasks:
        log.info("step=analyze-tickets result=no_tasks_to_act_on")
        return 0

    # ── Step 2: Draft comments ───────────────────────────────────────────────
    step2_prompt = (
        "Draft one comment for each ticket in the list below. "
        "Use the `tier` field to determine tone: "
        "tier 1 = warm and reassuring, tier 2 = neutral and informational, tier 3 = professional and firm. "
        "Use the `status`, `reason_flagged`, `days`, and `title` fields to make each comment specific to that ticket.\n\n"
        f"Tickets needing comments:\n{json.dumps(flagged_tasks, indent=2)}\n\n"
        "Return ONLY a JSON array matching the output schema in your instructions. "
        "Include every ticket — do not skip any."
    )
    step2_flags = [
        "--tools", "bash",
        "--skill", f"{SKILL_BASE}/cgrs/evaluate-actions/SKILL.md",
    ]

    try:
        step2_text = run_step_logged("draft-comments", step2_prompt, step2_flags)
    except (StepError, StepTimeoutError):
        return 1

    try:
        comments = parse_json(step2_text, "draft-comments")
        validate(comments, STEP2_SCHEMA, "draft-comments")
    except ValueError as exc:
        log.error("%s", exc)
        return 1

    if not comments:
        log.info("step=draft-comments result=no_comments_to_post")
        return 0

    log.info("step=draft-comments comment_count=%d", len(comments))

    # ── Step 3: Post comments ────────────────────────────────────────────────
    step3_prompt = (
        "Post the following comments to their respective tickets using the cgrs CLI.\n\n"
        f"Comments to post:\n{json.dumps(comments, indent=2)}\n\n"
        "Return ONLY a JSON array — one object per ticket, no extra text:\n"
        '[{"ticket_id": "<UUID>", "status": "posted"}, '
        '{"ticket_id": "<UUID>", "status": "failed"}]\n\n'
        "Use \"posted\" if the command exited 0, \"failed\" if it did not. "
        "Include every ticket — do not skip any."
    )
    step3_flags = [
        "--tools", "bash",
        "--skill", f"{SKILL_BASE}/cgrs/write-comments/SKILL.md",
    ]

    try:
        step3_text = run_step_logged("post-comments", step3_prompt, step3_flags, timeout=300)
    except (StepError, StepTimeoutError):
        return 1

    log.debug("step=post-comments raw_output=%r", step3_text[:500])
    try:
        results = parse_json(step3_text, "post-comments")
        validate(results, STEP3_SCHEMA, "post-comments")
    except ValueError as exc:
        log.error("%s", exc)
        log.error("step=post-comments raw_output=%r", step3_text[:500])
        return 1

    failed = [r for r in results if r.get("status") == "failed"]
    if failed:
        for f in failed:
            log.error("step=post-comments ticket_id=%s status=failed", f["ticket_id"])
        return 1

    log.info("step=post-comments posted_count=%d", len(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
