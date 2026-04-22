FROM cgrs-pi-base

# Put uv-managed Python in a world-readable location so appuser can execute it
ENV UV_PYTHON_INSTALL_DIR=/opt/uv/python

# Copy uv workspace root config
COPY cgrs-agent-stack/pyproject.toml /workspace/pyproject.toml
COPY cgrs-agent-stack/uv.lock /workspace/uv.lock

# Copy shared pi-rpc library
COPY cgrs-agent-stack/shared/ /workspace/shared/

# Copy agent source
COPY cgrs-agent-stack/agents/assistant-to-the-manager/ /workspace/agents/assistant-to-the-manager/

WORKDIR /workspace

# Install agent Python dependencies
RUN uv sync --package assistant-to-the-manager --no-dev

# Install cgrs-cli from local monorepo path
# For production: replace with a versioned release or PyPI package
RUN --mount=type=bind,source=cgrs-cli,target=/cgrs-cli \
    uv pip install /cgrs-cli

ENV PI_CODING_AGENT_DIR=/workspace/agents/assistant-to-the-manager/.pi
ENV PATH="/workspace/.venv/bin:$PATH"

RUN chown -R appuser:appuser /workspace

USER appuser
WORKDIR /workspace/agents/assistant-to-the-manager
