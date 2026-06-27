# Maintainer Workbench

Maintainer Workbench is a security-first, human-in-the-loop workbench for authorized open-source maintenance.

It helps maintainers collect issue context, draft minimal patch candidates, run sandbox validation, and prepare reviewable PR artifacts without giving an agent unchecked write access to public repositories.

The GitHub repository is still `x1aodai/MiMo-Maintainer` for link stability, but the public project name is **Maintainer Workbench**.

[![CI](https://github.com/x1aodai/MiMo-Maintainer/actions/workflows/ci.yml/badge.svg)](https://github.com/x1aodai/MiMo-Maintainer/actions/workflows/ci.yml)

> Status: early MVP. By default `GITHUB_WRITE_ENABLED=false`, so the app does not push branches or create pull requests. Issue metadata collection is read-only; task execution requires `AUTHORIZED_REPOS` unless the gate is explicitly disabled for local experiments.

## OpenAI Codex For OSS Fit

This project is built for the maintenance work described by the Codex for Open Source program: issue triage, PR preparation, security review support, release workflow assistance, and repeatable code-quality checks for open-source repositories.

API credits would be used only for authorized OSS maintenance tasks:

- issue triage and reproduction planning;
- minimal patch planning and test generation;
- PR review summaries and risk notes;
- changelog and release-note drafts;
- security-finding triage and maintainer-facing explanations.

The project does not scan, patch, test, comment on, or write to repositories without owner or maintainer authorization. Public comments, PR creation, release actions, and other write operations require human approval.

## Why Maintainers Need It

Small and medium OSS maintainers spend significant time on repetitive but important work:

- triaging issue reports and reproducing failures;
- identifying minimal, reviewable patch candidates;
- running lint, test, and build checks in a controlled environment;
- summarizing pull requests and risk areas;
- preparing changelogs and release notes;
- documenting security boundaries for automation.

Maintainer Workbench turns those workflows into auditable maintainer tasks. It is not an automatic merge bot.

## Safety Model

- **Authorized repositories only:** clone, patch, test, push, and PR operations are blocked unless the repository is explicitly allowlisted or the gate is disabled for local development.
- **No GitHub writes by default:** PR creation requires both task-level `create_pr=true` and `GITHUB_WRITE_ENABLED=true`.
- **Patch policy:** generated diffs are checked for path traversal, sensitive files, workflow changes, excessive size, and possible secrets before apply.
- **Secret redaction:** task logs, LLM previews, artifacts, sandbox excerpts, and PR bodies are redacted before storage or display.
- **Untrusted input boundaries:** issue bodies, PR text, comments, repository files, logs, and test output are treated as untrusted context.
- **Sandbox validation:** Docker-based checks run with configurable timeout, CPU, memory, image, and network mode.

Current limitations are documented in [docs/security-boundaries.md](docs/security-boundaries.md).

## Supported Workflows

- Issue triage and context collection.
- Candidate patch drafting.
- Patch policy and risk reporting.
- Sandbox validation.
- Maintainer-reviewed PR preparation.
- Release and changelog drafting as a roadmap workflow.
- Security triage and boundary documentation.

## Architecture

```mermaid
flowchart LR
    A["Maintainer selects authorized repo and issue"] --> B["Repository and issue metadata"]
    B --> C["Repository analyzer"]
    C --> D["OpenAI-compatible coding agent"]
    D --> E["Patch policy"]
    E --> F["Docker sandbox validation"]
    F --> G["Artifacts, logs, risk report"]
    G --> H["Human maintainer review"]
    H --> I["Optional PR creation when writes are enabled"]
```

## Repository Layout

```txt
mimo-maintainer/
|-- backend/                 # FastAPI backend
|   |-- app/
|   |   |-- routers/         # API routes
|   |   |-- security/        # repository gate, patch policy, redaction
|   |   |-- services/        # GitHub, repo analysis, agent, sandbox, PR
|   |   `-- worker/          # Celery worker
|   `-- tests/
|-- frontend/                # Next.js dashboard
|-- configs/                 # provider and agent config examples
|-- docs/                    # architecture, workflows, security boundaries
|-- sandbox/                 # sandbox Dockerfile examples
|-- scripts/                 # local scripts
`-- docker-compose.yml
```

## Quickstart

### 1. Prepare Dependencies

- Python 3.11+
- Node.js 20+
- Docker Desktop or Docker Engine
- Git

### 2. Configure Environment

```bash
cp .env.example .env
```

Minimum local configuration:

```env
AUTHORIZED_REPOS=x1aodai/MiMo-Maintainer
REQUIRE_AUTHORIZED_REPO=true
GITHUB_WRITE_ENABLED=false
LLM_PROVIDER=OpenAI
LLM_API_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-5.4-mini
```

Add `LLM_API_KEY` and `GITHUB_TOKEN` only in your local `.env`. Do not commit secrets.

### 3. Run the Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend docs: <http://localhost:8000/docs>

### 4. Run the Frontend

```bash
cd frontend
npm install
npm run dev
```

Dashboard: <http://localhost:3000>

### 5. Run With Docker Compose

```bash
cp .env.example .env
mkdir -p .mimo-workspace
docker compose up --build
```

Default services:

- Frontend: <http://localhost:3000>
- Backend: <http://localhost:8000>
- Redis: localhost:6379

## API Examples

Collect public issue metadata:

```bash
curl -X POST http://localhost:8000/api/repositories/collect \
  -H 'Content-Type: application/json' \
  -d '{"repo_url":"https://github.com/x1aodai/MiMo-Maintainer","limit":10}'
```

Create a maintainer task for an authorized repository:

```bash
curl -X POST http://localhost:8000/api/tasks \
  -H 'Content-Type: application/json' \
  -d '{"repo_id":1,"issue_id":1,"create_pr":false}'
```

View task status and logs:

```bash
curl http://localhost:8000/api/tasks
curl http://localhost:8000/api/tasks/1/logs
```

## GitHub Writes And PRs

GitHub writes are off by default:

```env
GITHUB_WRITE_ENABLED=false
```

Creating a PR requires:

1. the repository is authorized;
2. the task request sets `create_pr=true`;
3. `GITHUB_WRITE_ENABLED=true`;
4. the token has write permission to the target repository;
5. the maintainer has reviewed the patch and sandbox artifacts.

Generated branches use:

```txt
mimo/issue-<issue_number>-<task_id>
```

## Model Providers

The default configuration is OpenAI-first and provider-agnostic through OpenAI-compatible Chat Completions APIs.

Use OpenAI directly:

```env
LLM_PROVIDER=OpenAI
LLM_API_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-5.4-mini
```

Use LiteLLM or another compatible gateway by changing `LLM_API_BASE_URL`, `LLM_MODEL`, and provider-specific environment values. See [configs/litellm.yaml](configs/litellm.yaml).

## Documentation

- [Security boundaries](docs/security-boundaries.md)
- [Threat model](docs/threat-model.md)
- [Maintainer workflows](docs/maintainer-workflows.md)
- [OpenAI Codex for OSS notes](docs/openai-codex-for-oss.md)
- [Roadmap](ROADMAP.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

## Roadmap

See [ROADMAP.md](ROADMAP.md) for the v0.1 to v0.4 plan, including CLI dry-run workflows, deterministic fixtures, a GitHub Action wrapper, stronger sandbox isolation, an approval queue, and pilot repository dogfooding.

## License

MIT. See [LICENSE](LICENSE).
