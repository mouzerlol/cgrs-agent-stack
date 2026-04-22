# Pi Agent Stack — Architecture Research Findings

**Date:** 2026-04-19  
**Status:** Approved direction, pre-implementation

---

## What We're Building

A macOS-scheduled system that runs deterministic multi-step workflows. Each workflow step invokes a narrowly-scoped pi coding agent over RPC. Agents are meaningfully different from each other — different system prompts, tool permissions, skills, and optionally different models. Each agent type lives in its own Docker container.

---

## Chosen Architecture

```
launchd (macOS schedule)
  └─▶ docker exec <agent-container> python workflow_runner.py
        └─▶ Workflow Harness (Python)
              ├─ Step 1: spawn pi --mode rpc --no-session
              │           send prompt via JSONL stdin
              │           read stdout until agent_end
              │           validate output
              │           terminate pi process
              ├─ Step 2: spawn pi (same or different agent flags)
              │           send next prompt with step 1 output baked in
              │           validate output
              │           terminate pi process
              └─ Step N: write results
```

### Layer responsibilities

| Layer | What | Concern |
|-------|------|---------|
| **launchd** | macOS plist, schedules `docker exec` | WHEN to run |
| **Docker container** | One container per agent type | WHO the agent is, what it's allowed to do |
| **workflow_runner.py** | Python harness, step sequencing, validation | WHAT steps, in what order, validated how |
| **pi process** | `pi --mode rpc --no-session` | HOW to reason, which tools to call |

---

## Key Decisions Made

### One container per agent type
Each agent type is an isolated Docker service with its identity baked into the container:
- `SYSTEM.md` defines who the agent is
- `--tools` caps what it can do
- `--skill` pre-loads domain capabilities
- `PI_CODING_AGENT_DIR` fully isolates config

### One pi process per workflow step
Each step spawns a fresh `pi --mode rpc --no-session` subprocess, sends one prompt, waits for `agent_end`, validates output, then terminates. No shared state between steps — the Python harness owns inter-step data passing.

**Trade-off accepted:** pi has a startup cost per step. This is acceptable because:
- Steps are not latency-sensitive (scheduled batch jobs)
- Clean state per step is more important than speed
- Crash isolation is free (dead subprocess doesn't affect harness)

---

## Pi RPC Protocol — What a Workflow Author Needs

### Spawn command
```bash
pi --mode rpc --no-session \
   [--tools read,bash]     \
   [--skill /app/skills/agent.md]
```
`--no-session` prevents disk writes. Identity comes from container config, not flags.

### JSONL framing
- **Strict LF (`\n`) delimited** — split on `\n` only
- Python's `readline()` is safe; do not use anything that splits on Unicode line separators (U+2028, U+2029)
- Every command written to stdin must end with `\n` and be flushed

### Sending a prompt (stdin → pi)
```json
{"type": "prompt", "message": "Your step prompt here\n\nContext: <step_1_output>"}
```

### Waiting for completion (stdout ← pi)
Read lines until you see:
```json
{"type": "agent_end", "messages": [...]}
```
The `messages` array contains the full conversation: user messages, assistant messages, tool calls, tool results.

### Extracting the agent's answer
Option A — parse `agent_end.messages`, find the last `role: "assistant"` entry, extract its `content[].text`.  
Option B — after `agent_end`, send a second command and read its `response`:
```json
{"type": "get_last_assistant_text"}
```

### Other events worth monitoring
| Event | When to care |
|-------|-------------|
| `tool_execution_end` with `isError: true` | Step failed a tool call |
| `auto_retry_end` with `success: false` | LLM call failed after retries |
| `compaction_start` | Context overflowed mid-step (should not happen with `--no-session` + short steps) |

### Aborting a hung step
```json
{"type": "abort"}
```
Then terminate the subprocess. Set a per-step timeout in the harness.

---

## Agent Identity Model

Everything that makes one agent different from another lives in the container.

### Files (loaded from `PI_CODING_AGENT_DIR`)

| File | Purpose |
|------|---------|
| `.pi/SYSTEM.md` | Replaces the default pi system prompt entirely — this is the agent's persona |
| `.pi/AGENTS.md` | Additional context injected into every conversation |
| `.pi/settings.json` | Default model, thinking level, compaction behavior |
| `.pi/skills/` | Pre-loaded skill markdown files |

### CLI flags (passed at spawn time)

| Flag | Controls |
|------|---------|
| `--tools read,bash,edit,write` | Which built-in tools the agent can call |
| `--no-tools` | Completely disables built-in tools (analysis-only agents) |
| `--model anthropic/claude-sonnet-4-6` | Which model backs this agent |
| `--thinking high` | Extended reasoning for complex steps |
| `--skill /app/skills/extra.md` | Load an additional skill at runtime |

### Environment variables

| Variable | Purpose |
|----------|---------|
| `PI_CODING_AGENT_DIR` | Points to this agent's config directory (set in Dockerfile) |
| `ANTHROPIC_API_KEY` | API key (injected at runtime, not baked into image) |

---

## Proposed Repository Structure

```
cgrs-agent-stack/
├── docs/
│   └── pi-agent-architecture.md       ← this file
├── agents/
│   ├── base/
│   │   └── Dockerfile                 # shared base image (node:24 + pi install)
│   ├── researcher/
│   │   ├── Dockerfile                 # FROM cgrs-pi-base
│   │   ├── .pi/
│   │   │   ├── SYSTEM.md              # researcher persona
│   │   │   └── skills/
│   │   └── workflow_runner.py         # researcher workflow steps
│   ├── writer/
│   │   ├── Dockerfile
│   │   ├── .pi/
│   │   │   └── SYSTEM.md              # writer persona
│   │   └── workflow_runner.py
│   └── validator/
│       ├── Dockerfile
│       ├── .pi/
│       │   ├── SYSTEM.md              # validator persona
│       │   └── settings.json          # read-only tools
│       └── workflow_runner.py
├── shared/
│   └── pi_rpc.py                      # Python RPC client (spawn, send, await agent_end)
├── docker-compose.yml                 # all agent services
└── launchd/
    └── com.cgrs.agent-stack.plist     # macOS schedule
```

---

## Python RPC Client Shape (to be implemented)

```python
# shared/pi_rpc.py — not yet written, sketch only
import subprocess, json, threading

def run_step(prompt: str, pi_flags: list[str], timeout: int = 120) -> dict:
    """
    Spawns pi in RPC mode, sends one prompt, returns agent_end payload.
    Raises StepError on timeout, tool error, or retry exhaustion.
    """
    proc = subprocess.Popen(
        ["pi", "--mode", "rpc", "--no-session"] + pi_flags,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    proc.stdin.write(json.dumps({"type": "prompt", "message": prompt}) + "\n")
    proc.stdin.flush()

    for line in iter(proc.stdout.readline, ""):
        event = json.loads(line)
        if event["type"] == "agent_end":
            proc.terminate()
            return event
        # surface tool errors, retry failures here

    raise StepError("pi process exited before agent_end")
```

---

## Open Questions

These are not yet decided and should be resolved before implementation begins.

1. **Inter-step data format** — how does the harness pass step N output to step N+1? Raw text baked into the prompt string? Structured JSON? A shared temp file in the container?

2. **Validation strategy** — what does "validate output" mean per step? Schema check on extracted JSON? LLM-as-judge via a separate validator agent? Regex/keyword assertions?

3. **Retry policy** — if a step's output fails validation, do we re-prompt the same pi process (impossible — it's terminated), spawn a new one with a correction prompt, or fail the workflow?

4. **launchd plist structure** — one plist per agent workflow, or one plist that dispatches to named workflows? How are logs captured (`StandardOutPath`/`StandardErrorPath`)?

5. **API key management** — `ANTHROPIC_API_KEY` injected via `docker-compose.yml` env section from host `.env`? Or Docker secrets? Decision affects security posture.

6. **Per-agent model selection** — which agents warrant stronger models (Opus) vs faster/cheaper (Haiku)? Cost implications of scheduled batch runs.

7. **Base image strategy** — does the base Dockerfile install pi globally (`npm install -g`) or use `npx`? Pinned version vs latest?

---

## Sources

- [pi-mono coding-agent README](https://github.com/badlogic/pi-mono/blob/main/packages/coding-agent/README.md)
- [RPC protocol spec](https://github.com/badlogic/pi-mono/blob/main/packages/coding-agent/docs/rpc.md)
- [SDK reference](https://github.com/badlogic/pi-mono/blob/main/packages/coding-agent/docs/sdk.md)
- [pi npm package](https://www.npmjs.com/package/@mariozechner/pi-coding-agent)
- [pi-coding-agent-container (community Docker setup)](https://github.com/gni/pi-coding-agent-container)
