## ADDED Requirements

### Requirement: Spawn pi in RPC mode
The `cgrs-pi-rpc` package SHALL provide a `run_step` function that spawns a `pi --mode rpc --no-session` subprocess, sends a single prompt via JSONL stdin, reads stdout until `agent_end` is received, and returns the full event payload.

#### Scenario: Successful step execution
- **WHEN** `run_step` is called with a prompt string and optional pi flags
- **THEN** pi is spawned, the prompt is sent as `{"type": "prompt", "message": "<prompt>\n"}` followed by a newline and flush, and the `agent_end` event dict is returned

#### Scenario: Process terminates after agent_end
- **WHEN** an `agent_end` event is received
- **THEN** the pi subprocess is terminated before `run_step` returns

### Requirement: Step timeout enforcement
`run_step` SHALL accept a `timeout` parameter (integer seconds, default 120) and raise `StepTimeoutError` if `agent_end` is not received within that duration.

#### Scenario: Timeout exceeded
- **WHEN** pi does not emit `agent_end` within the timeout
- **THEN** an abort command `{"type": "abort"}` is sent, the subprocess is terminated, and `StepTimeoutError` is raised

### Requirement: Error event detection
`run_step` SHALL raise `StepError` when it receives a `tool_execution_end` event with `isError: true` or an `auto_retry_end` event with `success: false`.

#### Scenario: Tool execution error
- **WHEN** a `tool_execution_end` event is received with `isError: true`
- **THEN** `StepError` is raised with the event details included in the message

#### Scenario: LLM retry exhaustion
- **WHEN** an `auto_retry_end` event is received with `success: false`
- **THEN** `StepError` is raised

### Requirement: Extract assistant text helper
The package SHALL provide an `extract_text` function that accepts an `agent_end` event dict and returns the last assistant message text content as a string.

#### Scenario: Extract from agent_end messages
- **WHEN** `extract_text` is called with a valid `agent_end` payload
- **THEN** the text content of the last `role: "assistant"` message is returned

#### Scenario: No assistant message present
- **WHEN** the `agent_end` messages array contains no assistant entries
- **THEN** `ExtractionError` is raised

### Requirement: JSONL stdin framing
All stdin writes to the pi subprocess SHALL use strict LF (`\n`) line termination and be flushed immediately after writing.

#### Scenario: Prompt write format
- **WHEN** a prompt is sent to stdin
- **THEN** it is written as a single JSON object followed by exactly `\n` and `flush()` is called
