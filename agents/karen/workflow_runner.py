import json
import logging
import os
import sys
import time
from uuid import UUID

import jsonschema
import psycopg

from cgrs_pi_rpc import StepError, StepTimeoutError, extract_text, run_step

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)

SKILL_BASE = "/workspace/agents/karen/.pi/skills"


def load_skill(name: str) -> str:
    path = f"{SKILL_BASE}/cgrs/{name}/SKILL.md"
    with open(path) as f:
        return f.read()
BODY_TEXT_MAX = 2000

STEP1_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["email_id", "is_issue", "category", "summary", "suggested_priority"],
        "properties": {
            "email_id": {"type": "string"},
            "is_issue": {"type": "boolean"},
            "category": {"type": ["string", "null"]},
            "summary": {"type": ["string", "null"]},
            "suggested_priority": {
                "type": ["string", "null"],
                "enum": ["urgent", "high", "medium", "low", None],
            },
        },
    },
}

STEP2_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["email_id", "title", "description", "priority"],
        "properties": {
            "email_id": {"type": "string"},
            "title": {"type": "string", "minLength": 1, "maxLength": 120},
            "description": {"type": "string", "minLength": 1},
            "priority": {
                "type": "string",
                "enum": ["urgent", "high", "medium", "low"],
            },
        },
    },
}

STEP3_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["email_id", "status"],
        "properties": {
            "email_id": {"type": "string"},
            "status": {"type": "string", "enum": ["created", "failed"]},
            "task_id": {"type": ["string", "null"]},
        },
    },
}


def db_connect() -> psycopg.Connection:
    required = ["DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        log.error("Missing required env vars: %s", ", ".join(missing))
        sys.exit(1)
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )


def fetch_batch(conn: psycopg.Connection, limit: int) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, sender_email, sender_name, subject, body_text
            FROM bronze.emails
            WHERE processed_at IS NULL
              AND cgrs_task_id IS NULL
            ORDER BY received_at
            LIMIT %s
            """,
            (limit,),
        )
        rows = cur.fetchall()
    return [
        {
            "id": str(row[0]),
            "sender_email": row[1],
            "sender_name": row[2],
            "subject": row[3],
            "body_text": (row[4] or "")[:BODY_TEXT_MAX],
        }
        for row in rows
    ]


def mark_non_issues(conn: psycopg.Connection, email_ids: list[str]) -> None:
    if not email_ids:
        return
    uuids = [UUID(eid) for eid in email_ids]
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE bronze.emails SET is_issue = false, processed_at = NOW() WHERE id = ANY(%s)",
            (uuids,),
        )
    conn.commit()


def mark_created(conn: psycopg.Connection, email_id: str, task_id: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE bronze.emails SET cgrs_task_id = %s, is_issue = true, processed_at = NOW() WHERE id = %s",
            (task_id, UUID(email_id)),
        )
    conn.commit()


def run_step_logged(name: str, prompt: str, pi_flags: list[str], timeout: int = 180) -> str:
    start = time.monotonic()
    log.info("step=%s status=starting", name)
    try:
        event = run_step(prompt, pi_flags=pi_flags, timeout=timeout)
        text = extract_text(event)
        elapsed = time.monotonic() - start
        log.info("step=%s status=success elapsed=%.1fs", name, elapsed)
        return text
    except (StepError, StepTimeoutError) as exc:
        elapsed = time.monotonic() - start
        log.error("step=%s status=failed elapsed=%.1fs error=%s", name, elapsed, exc)
        raise


def parse_json(text: str, step_name: str) -> list:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Step {step_name} did not return valid JSON: {exc}") from exc


def validate(data: list, schema: dict, step_name: str) -> None:
    try:
        jsonschema.validate(data, schema)
    except jsonschema.ValidationError as exc:
        raise ValueError(f"Step {step_name} output failed validation: {exc.message}") from exc


def main() -> int:
    batch_size = int(os.environ.get("KAREN_BATCH_SIZE", "20"))
    board_id = os.environ.get("KAREN_BOARD_ID", "")
    if not board_id:
        log.error("KAREN_BOARD_ID env var is required")
        return 1

    conn = db_connect()

    # ── Pre-step: fetch unprocessed batch ────────────────────────────────────
    batch = fetch_batch(conn, batch_size)
    if not batch:
        log.info("status=no_emails_to_process")
        return 0

    log.info("status=batch_fetched count=%d", len(batch))
    batch_ids = {row["id"] for row in batch}

    # ── Step 1: Triage emails ─────────────────────────────────────────────────
    skill_triage = load_skill("triage-emails")
    step1_prompt = (
        f"{skill_triage}\n\n"
        "---\n\n"
        "Classify each of the following emails using the guidelines above. "
        "Return ONLY a JSON array — one entry per email, both issues and non-issues. "
        "Every email id in the input must appear in your output. "
        "Do not wrap the array in an object.\n\n"
        f"Emails:\n{json.dumps(batch, indent=2)}"
    )
    step1_flags: list[str] = []

    try:
        step1_text = run_step_logged("triage-emails", step1_prompt, step1_flags)
    except (StepError, StepTimeoutError):
        return 1

    try:
        classifications = parse_json(step1_text, "triage-emails")
        validate(classifications, STEP1_SCHEMA, "triage-emails")
    except ValueError as exc:
        log.error("%s", exc)
        return 1

    # Verify all batch IDs are present in the response
    returned_ids = {entry["email_id"] for entry in classifications}
    missing_ids = batch_ids - returned_ids
    if missing_ids:
        log.error("step=triage-emails missing_ids=%s", missing_ids)
        return 1

    # ── Mid-step: mark non-issues processed ──────────────────────────────────
    non_issue_ids = [e["email_id"] for e in classifications if not e["is_issue"]]
    mark_non_issues(conn, non_issue_ids)
    if non_issue_ids:
        log.info("step=triage-emails non_issues_marked=%d", len(non_issue_ids))

    batch_by_id = {row["id"]: row for row in batch}
    issues = [
        {**e, "sender_name": batch_by_id[e["email_id"]]["sender_name"], "sender_email": batch_by_id[e["email_id"]]["sender_email"]}
        for e in classifications if e["is_issue"]
    ]
    if not issues:
        log.info("step=triage-emails result=no_issues_found")
        return 0

    log.info("step=triage-emails issues_found=%d", len(issues))

    # ── Step 2: Draft task specs ──────────────────────────────────────────────
    skill_draft = load_skill("draft-tasks")
    step2_prompt = (
        f"{skill_draft}\n\n"
        "---\n\n"
        "For each of the following classified issues, write a well-formed CGRS task specification "
        "using the guidelines above. "
        "Return ONLY a JSON array — one entry per issue. Do not wrap the array in an object.\n\n"
        f"Issues:\n{json.dumps(issues, indent=2)}"
    )
    step2_flags: list[str] = []

    try:
        step2_text = run_step_logged("draft-tasks", step2_prompt, step2_flags)
    except (StepError, StepTimeoutError):
        return 1

    try:
        task_specs = parse_json(step2_text, "draft-tasks")
        validate(task_specs, STEP2_SCHEMA, "draft-tasks")
    except ValueError as exc:
        log.error("%s", exc)
        return 1

    log.info("step=draft-tasks specs_count=%d", len(task_specs))

    # ── Step 3: Create tasks ──────────────────────────────────────────────────
    skill_create = load_skill("create-tasks")
    step3_prompt = (
        f"{skill_create}\n\n"
        "---\n\n"
        f"Create each of the following tasks on board {board_id} with status backlog. "
        f"Use --board-id {board_id} --status backlog for every cgrs tasks create call. "
        "Return ONLY a JSON array — one entry per task spec. Do not wrap the array in an object.\n\n"
        f"Task specs:\n{json.dumps(task_specs, indent=2)}"
    )
    step3_flags = ["--tools", "bash"]

    try:
        step3_text = run_step_logged("create-tasks", step3_prompt, step3_flags, timeout=300)
    except (StepError, StepTimeoutError):
        return 1

    try:
        results = parse_json(step3_text, "create-tasks")
        validate(results, STEP3_SCHEMA, "create-tasks")
    except ValueError as exc:
        log.error("%s", exc)
        return 1

    # ── Post-step: mark issues processed ─────────────────────────────────────
    failures = []
    for result in results:
        if result["status"] == "created" and result.get("task_id"):
            mark_created(conn, result["email_id"], result["task_id"])
            log.info("step=create-tasks email_id=%s task_id=%s status=created", result["email_id"], result["task_id"])
        else:
            failures.append(result["email_id"])
            log.error("step=create-tasks email_id=%s status=failed", result["email_id"])

    created_count = len(results) - len(failures)
    log.info("step=create-tasks created=%d failed=%d", created_count, len(failures))

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
