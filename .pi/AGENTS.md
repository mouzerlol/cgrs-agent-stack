# Agent Stack Context

## Python Tooling

Always use `uv` for Python package management. Never use `pip`, `pip3`, `poetry`, or `pipenv`.

- Install packages: `uv add <package>`
- Run scripts: `uv run python <script>`
- Create venvs: `uv venv`
- Sync deps: `uv sync`
