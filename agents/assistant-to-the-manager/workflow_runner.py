import json
import logging
import sys
import time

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

STEP1_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["ticket_id", "title", "status", "reason_flagged", "tier", "tiers_posted", "days"],
        "properties": {
            "ticket_id": {"type": "string"},
            "title": {"type": "string"},
            "status": {"type": "string", "enum": ["backlog", "todo", "in_progress"]},
            "reason_flagged": {"type": "string"},
            "tier": {"type": "integer", "enum": [1, 2, 3]},
            "tiers_posted": {"type": "integer", "minimum": 0},
            "days": {"type": "integer", "minimum": 0},
        },
    },
}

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
    # strip markdown code fences if present
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Step {step_name} did not return valid JSON: {exc}") from exc


def main() -> int:
    # ── Step 1: Read work tasks ──────────────────────────────────────────────
    step1_prompt = (
        "Fetch every open ticket on the CGRS board (backlog, todo, in_progress), "
        "get full detail for each one, apply the escalation rules from your instructions, "
        "and return only tickets that need a new comment posted. "
        "Return ONLY a JSON array matching the output schema in your instructions. "
        "Return [] if no tickets need action."
    )
    step1_flags = [
        "--tools", "bash",
        "--skill", f"{SKILL_BASE}/cgrs/read-work-tasks/SKILL.md",
    ]

    try:
        step1_text = run_step_logged("read-work-tasks", step1_prompt, step1_flags)
    except (StepError, StepTimeoutError):
        return 1

    try:
        flagged_tasks = parse_json(step1_text, "read-work-tasks")
        validate(flagged_tasks, STEP1_SCHEMA, "read-work-tasks")
    except ValueError as exc:
        log.error("%s", exc)
        return 1

    if not flagged_tasks:
        log.info("step=read-work-tasks result=no_tasks_to_act_on")
        return 0

    log.info("step=read-work-tasks flagged_count=%d", len(flagged_tasks))

    # ── Step 2: Evaluate actions ─────────────────────────────────────────────
    step2_prompt = (
        "Draft one comment for each ticket in the list below. "
        "Use the `tier` field to determine tone: "
        "tier 1 = warm and reassuring, tier 2 = neutral and informational, tier 3 = professional and firm. "
        "Use the `status`, `reason_flagged`, `days`, and `title` fields to make comments specific to each ticket.\n\n"
        f"Tickets needing comments:\n{json.dumps(flagged_tasks, indent=2)}\n\n"
        "Return ONLY a JSON array matching the output schema in your instructions. "
        "Include every ticket — do not skip any."
    )
    step2_flags = [
        "--tools", "bash",
        "--skill", f"{SKILL_BASE}/cgrs/evaluate-actions/SKILL.md",
    ]

    try:
        step2_text = run_step_logged("evaluate-actions", step2_prompt, step2_flags)
    except (StepError, StepTimeoutError):
        return 1

    try:
        comments = parse_json(step2_text, "evaluate-actions")
        validate(comments, STEP2_SCHEMA, "evaluate-actions")
    except ValueError as exc:
        log.error("%s", exc)
        return 1

    if not comments:
        log.info("step=evaluate-actions result=no_comments_to_post")
        return 0

    log.info("step=evaluate-actions comment_count=%d", len(comments))

    # ── Step 3: Write comments ───────────────────────────────────────────────
    step3_prompt = (
        "Post the following comments to their respective tickets using the cgrs CLI.\n\n"
        f"Comments to post:\n{json.dumps(comments, indent=2)}\n\n"
        "Return ONLY a JSON array with the result of each post attempt, "
        "matching the output schema in your instructions. "
        "Include every ticket — do not skip any."
    )
    step3_flags = [
        "--tools", "bash",
        "--skill", f"{SKILL_BASE}/cgrs/write-comments/SKILL.md",
    ]

    try:
        step3_text = run_step_logged("write-comments", step3_prompt, step3_flags)
    except (StepError, StepTimeoutError):
        return 1

    try:
        results = parse_json(step3_text, "write-comments")
        validate(results, STEP3_SCHEMA, "write-comments")
    except ValueError as exc:
        log.error("%s", exc)
        return 1

    failed = [r for r in results if r.get("status") == "failed"]
    if failed:
        for f in failed:
            log.error("step=write-comments ticket_id=%s status=failed", f["ticket_id"])
        return 1

    log.info("step=write-comments posted_count=%d", len(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
