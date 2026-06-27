# Contributing

Maintainer Workbench is an early OSS maintainer workbench. Contributions should keep the project safe by default and easy to audit.

## Local Setup

```bash
cp .env.example .env
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
```

For the dashboard:

```bash
cd frontend
npm install
npm run lint
npm run build
```

## Pull Request Expectations

- Keep changes small and reviewable.
- Add or update tests for behavioral changes.
- Update docs when changing maintainer workflows, permissions, model behavior, or security boundaries.
- Do not add automatic GitHub write behavior without a human approval gate.
- Treat issue bodies, PR text, comments, repository contents, logs, and test output as untrusted input.
- Do not commit secrets, tokens, generated databases, local workspaces, or sandbox artifacts.

## Security-Sensitive Changes

Security-sensitive changes include repository authorization, patch policy, secret redaction, sandbox execution, GitHub token handling, and prompt construction. These require explicit tests and documentation updates.
