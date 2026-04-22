FROM node:24-slim

# Install tini (init process) and build essentials
RUN apt-get update && apt-get install -y --no-install-recommends \
    tini \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Install pi coding agent (pinned)
RUN npm install -g @mariozechner/pi-coding-agent@0.67.68

# Non-root user
RUN useradd --create-home --shell /bin/bash appuser

ENTRYPOINT ["tini", "--"]
CMD ["sleep", "infinity"]
