import json
import logging
import subprocess
import threading

_log = logging.getLogger(__name__)


class StepError(Exception):
    pass


class StepOverloadedError(StepError):
    pass


class StepTimeoutError(StepError):
    pass


class ExtractionError(Exception):
    pass


def _run_step_inner(
    prompt: str,
    pi_flags: list[str],
    timeout: int,
) -> dict:
    cmd = ["pi", "--mode", "rpc", "--no-session"] + pi_flags
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )

    timed_out = False

    def _on_timeout():
        nonlocal timed_out
        timed_out = True
        try:
            proc.stdin.write(json.dumps({"type": "abort"}) + "\n")
            proc.stdin.flush()
        except Exception:
            pass
        proc.terminate()

    timer = threading.Timer(timeout, _on_timeout)
    timer.start()

    try:
        proc.stdin.write(json.dumps({"type": "prompt", "message": prompt}) + "\n")
        proc.stdin.flush()

        for line in iter(proc.stdout.readline, ""):
            line = line.rstrip("\n")
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue

            event_type = event.get("type", "")

            if event_type == "agent_end":
                for msg in reversed(event.get("messages", [])):
                    if msg.get("role") == "assistant" and msg.get("stopReason") == "error":
                        error_msg = str(msg.get("errorMessage", "unknown"))
                        if "overloaded" in error_msg or "529" in error_msg:
                            raise StepOverloadedError(f"Model overloaded: {error_msg}")
                        raise StepError(f"Model returned error: {error_msg}")
                return event

            if event_type == "auto_retry_end" and not event.get("success"):
                final_err = str(event.get("finalError", ""))
                if "overloaded" in final_err or "529" in final_err:
                    raise StepOverloadedError(f"Model overloaded: {event}")
                raise StepError(f"LLM retry exhausted: {event}")

    finally:
        timer.cancel()
        proc.terminate()
        proc.wait()

    if timed_out:
        raise StepTimeoutError(f"Step timed out after {timeout}s")

    raise StepError("pi process exited before agent_end")


def run_step(
    prompt: str,
    pi_flags: list[str] | None = None,
    timeout: int = 120,
    fallback_models: list[str] | None = None,
) -> dict:
    """
    Spawns pi in RPC mode, sends one prompt, returns the agent_end payload.
    Raises StepTimeoutError on timeout, StepError on tool error or retry exhaustion.
    On model overload, retries with each model in fallback_models before giving up.
    """
    models_to_try = [None] + list(fallback_models or [])
    for i, model in enumerate(models_to_try):
        flags = list(pi_flags or [])
        if model:
            flags = ["--model", model] + flags
        try:
            return _run_step_inner(prompt, flags, timeout)
        except StepOverloadedError:
            if i == len(models_to_try) - 1:
                raise
            next_model = models_to_try[i + 1]
            _log.warning("model overloaded, retrying with fallback=%s", next_model)


def extract_text(agent_end_event: dict) -> str:
    """Returns the last assistant message text from an agent_end payload."""
    messages = agent_end_event.get("messages", [])
    for msg in reversed(messages):
        if msg.get("role") == "assistant":
            content = msg.get("content", [])
            if isinstance(content, str):
                return content
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    return block["text"]
    raise ExtractionError(
        f"No assistant text found in agent_end event. "
        f"Keys: {list(agent_end_event.keys())}, "
        f"messages: {messages[:2] if messages else 'none'}"
    )
