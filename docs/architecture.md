# Architecture

```mermaid
flowchart LR
  UI[Next.js Dashboard] --> API[FastAPI API]
  API --> DB[(SQLite/PostgreSQL)]
  API --> Q[Celery/BackgroundTasks]
  Q --> G[GitHub Client]
  Q --> R[Repo Analyzer]
  Q --> A[MiMo Coding Agent]
  A --> L[MiMo/LiteLLM/OpenAI-compatible API]
  Q --> S[Docker Sandbox Test Runner]
  Q --> PR[GitHub PR Generator]
  Q --> DB
```

## Data flow

1. `POST /api/repositories/collect` parses the GitHub URL, calls GitHub issues API and stores repository/issues.
2. `POST /api/tasks` creates a `MaintenanceTask` and dispatches background execution.
3. Orchestrator clones the repository, creates a branch, analyzes files and commands.
4. Coding Agent asks the LLM for a strict JSON response with a unified diff.
5. Patch is applied with `git apply`.
6. Test Runner executes detected commands inside a Docker container mounted to `/workspace`.
7. If tests fail, logs are fed back to the model for another attempt.
8. If tests pass, changes are committed; if enabled, branch is pushed and PR is created.

## Key extension points

- `services/repo_analyzer.py`: improve file selection with embeddings or AST.
- `services/llm_client.py`: integrate native MiMo API or other model providers.
- `services/sandbox.py`: add stronger isolation, seccomp, network controls.
- `worker/tasks.py`: scale workers horizontally.
