# Claude Code Context for Maintainer Workbench

This project implements an automated maintainer agent:

1. Collect open issues from a GitHub repository.
2. Clone and analyze repository structure, dependency files and test commands.
3. Ask an OpenAI-compatible coding model to generate a unified diff patch.
4. Run install/test/lint/build commands in Docker sandbox.
5. On success, commit changes and optionally create a GitHub PR.

Important constraints:

- Never print or persist API secrets.
- Keep all external repository execution inside Docker.
- Any new LLM integration must log model, provider, prompt tokens, completion tokens, elapsed_ms and task_id.
- Default GitHub write operations must remain disabled unless explicitly enabled by environment variable.
