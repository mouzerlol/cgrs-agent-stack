import asyncio
import subprocess
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

AGENTS: dict[str, dict] = {
    "karen": {
        "display_name": "Karen",
        "tagline": "Inbox triage · task drafting",
        "description": (
            "Reads unprocessed email from bronze, classifies issues vs. noise, "
            "drafts CGRS task specs, and opens backlog tickets."
        ),
        "container": "karen",
        "command": ["uv", "run", "python", "workflow_runner.py"],
        "workdir": "/workspace/agents/karen",
        "runnable": True,
        "kind": "ambient",
    },
    "assistant-to-the-manager": {
        "display_name": "Assistant to the Manager",
        "tagline": "Ticket escalation · SLA nudges",
        "description": (
            "Sweeps open tickets, flags SLA breaches, and posts tiered escalation "
            "comments with tone matched to urgency."
        ),
        "container": "assistant-to-the-manager",
        "command": ["uv", "run", "python", "workflow_runner.py"],
        "workdir": "/workspace/agents/assistant-to-the-manager",
        "runnable": True,
        "kind": "ambient",
    },
    "n8n": {
        "display_name": "n8n",
        "tagline": "Workflow orchestration",
        "description": (
            "Visual workflow host. Use the editor at the external URL to author and "
            "schedule flows. Not triggered from this console."
        ),
        "container": "cgrs-n8n",
        "command": None,
        "workdir": None,
        "runnable": False,
        "kind": "service",
        "external_url": "http://localhost:5678",
    },
}


@dataclass
class Run:
    run_id: str
    agent: str
    started_at: str
    finished_at: Optional[str] = None
    status: str = "running"
    exit_code: Optional[int] = None
    lines: list[dict] = field(default_factory=list)


runs: dict[str, Run] = {}
runs_by_agent: dict[str, list[str]] = {name: [] for name in AGENTS}


def container_state(container: str) -> dict:
    try:
        result = subprocess.run(
            [
                "docker",
                "inspect",
                "--format",
                "{{.State.Status}}|{{.State.StartedAt}}",
                container,
            ],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode != 0:
            return {"status": "absent", "started_at": None}
        status, started_at = (result.stdout.strip().split("|") + [""])[:2]
        return {"status": status, "started_at": started_at or None}
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return {"status": "unknown", "started_at": None}


async def execute_run(run_id: str, agent_name: str) -> None:
    cfg = AGENTS[agent_name]
    run = runs[run_id]

    cmd = [
        "docker",
        "exec",
        "--workdir",
        cfg["workdir"],
        cfg["container"],
        *cfg["command"],
    ]

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        assert proc.stdout is not None
        while True:
            line_bytes = await proc.stdout.readline()
            if not line_bytes:
                break
            run.lines.append(
                {
                    "ts": datetime.now(timezone.utc).isoformat(),
                    "stream": "stdout",
                    "text": line_bytes.decode(errors="replace").rstrip("\n"),
                }
            )
        await proc.wait()
        run.exit_code = proc.returncode
        run.status = "success" if proc.returncode == 0 else "failed"
    except Exception as exc:  # noqa: BLE001
        run.lines.append(
            {
                "ts": datetime.now(timezone.utc).isoformat(),
                "stream": "stderr",
                "text": f"[dashboard] exec failed: {exc}",
            }
        )
        run.status = "failed"
        run.exit_code = -1
    finally:
        run.finished_at = datetime.now(timezone.utc).isoformat()


app = FastAPI(title="CGRS Dispatch")

TEMPLATE = (Path(__file__).parent / "templates" / "index.html").read_text()


def serialize_run(run: Run) -> dict:
    return {
        "run_id": run.run_id,
        "agent": run.agent,
        "started_at": run.started_at,
        "finished_at": run.finished_at,
        "status": run.status,
        "exit_code": run.exit_code,
        "lines": run.lines,
    }


@app.get("/", response_class=HTMLResponse)
async def index() -> HTMLResponse:
    return HTMLResponse(TEMPLATE)


@app.get("/api/agents")
async def list_agents() -> dict:
    out = []
    for name, cfg in AGENTS.items():
        latest_id = runs_by_agent[name][-1] if runs_by_agent[name] else None
        out.append(
            {
                "name": name,
                "display_name": cfg["display_name"],
                "tagline": cfg["tagline"],
                "description": cfg["description"],
                "container": cfg["container"],
                "runnable": cfg["runnable"],
                "kind": cfg["kind"],
                "external_url": cfg.get("external_url"),
                "container_state": container_state(cfg["container"]),
                "latest_run": serialize_run(runs[latest_id]) if latest_id else None,
            }
        )
    return {"agents": out, "now": datetime.now(timezone.utc).isoformat()}


@app.post("/api/agents/{name}/run")
async def trigger_run(name: str) -> dict:
    if name not in AGENTS:
        raise HTTPException(status_code=404, detail="unknown agent")
    cfg = AGENTS[name]
    if not cfg["runnable"]:
        raise HTTPException(status_code=400, detail="agent is not runnable")
    if runs_by_agent[name]:
        last = runs[runs_by_agent[name][-1]]
        if last.status == "running":
            raise HTTPException(status_code=409, detail="run already in progress")

    run_id = uuid.uuid4().hex[:12]
    run = Run(
        run_id=run_id,
        agent=name,
        started_at=datetime.now(timezone.utc).isoformat(),
    )
    runs[run_id] = run
    runs_by_agent[name].append(run_id)
    asyncio.create_task(execute_run(run_id, name))
    return {"run_id": run_id}


@app.get("/api/runs/{run_id}")
async def get_run(run_id: str) -> dict:
    if run_id not in runs:
        raise HTTPException(status_code=404)
    return serialize_run(runs[run_id])
