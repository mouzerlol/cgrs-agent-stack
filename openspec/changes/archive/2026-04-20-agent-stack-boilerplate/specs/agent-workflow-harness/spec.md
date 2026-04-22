## ADDED Requirements

### Requirement: Sequential step execution
Each agent's `workflow_runner.py` SHALL execute workflow steps sequentially, passing the JSON output of step N as a string baked into the prompt of step N+1.

#### Scenario: Output flows to next step
- **WHEN** step 1 completes and returns a JSON string
- **THEN** step 2 is invoked with a prompt containing the step 1 output embedded as context

### Requirement: Per-step JSON schema validation
Each step SHALL validate its output against a defined JSON schema before passing it to the next step. If validation fails, the workflow SHALL raise `ValidationError` and halt.

#### Scenario: Valid output proceeds
- **WHEN** a step returns JSON that matches its expected schema
- **THEN** the next step is invoked

#### Scenario: Invalid output halts workflow
- **WHEN** a step returns JSON that does not match its expected schema
- **THEN** `ValidationError` is raised, the workflow halts, and an error is logged with the step name and validation details

### Requirement: Workflow exit codes
`workflow_runner.py` SHALL exit with code 0 on success and non-zero on any step failure (timeout, error event, validation failure).

#### Scenario: Successful workflow exits 0
- **WHEN** all steps complete and validate successfully
- **THEN** the process exits with code 0

#### Scenario: Step failure exits non-zero
- **WHEN** any step raises StepError, StepTimeoutError, or ValidationError
- **THEN** the process exits with a non-zero code

### Requirement: Per-step pi flags configuration
Each workflow step SHALL specify its pi invocation flags (tools, model, skill paths) as a list in code, not derived from environment variables.

#### Scenario: Step flags are explicit
- **WHEN** reading `workflow_runner.py`
- **THEN** each step's `pi_flags` list is visible in source, not assembled from env vars at runtime

### Requirement: Structured step logging
Each step SHALL log its name, start time, and outcome (success/failure with duration) to stdout.

#### Scenario: Step completes
- **WHEN** a step finishes (success or failure)
- **THEN** a log line is emitted with step name, status, and elapsed seconds
