# Security Boundaries

Maintainer Workbench handles untrusted repository and GitHub event content. The default design goal is to help maintainers prepare reviewable artifacts without giving automation unchecked write access.

## Repository Authorization

Task execution is limited by `AuthorizationGate`.

Protected operations include:

- clone or update repository;
- analyze repository contents for a maintainer task;
- generate and apply patches;
- run tests, lint, or build commands;
- commit, push, or create pull requests.

Configure authorized repositories with:

```env
AUTHORIZED_REPOS=x1aodai/MiMo-Maintainer,owner/repo
REQUIRE_AUTHORIZED_REPO=true
ALLOW_WILDCARD_AUTHORIZED_REPOS=false
```

Wildcard allowlists such as `owner/*` are disabled unless `ALLOW_WILDCARD_AUTHORIZED_REPOS=true`.

Read-only public issue metadata collection may be used for demos, but patching and sandbox execution require authorization.

## Human Approval

The current MVP prevents GitHub writes by default through `GITHUB_WRITE_ENABLED=false`. A task also has to request PR creation with `create_pr=true`.

The roadmap adds a dedicated approval queue. Until then, operators should review patch artifacts, risk reports, and sandbox logs before enabling write operations.

## Patch Policy

Generated diffs are inspected before apply. The first policy blocks:

- absolute paths and parent-directory traversal;
- `.env`, private key, certificate, `.ssh`, and `secrets` paths;
- `.github/workflows` changes unless explicitly allowed;
- excessive file count or diff line count;
- possible secrets inside patch text.

Relevant settings:

```env
PATCH_POLICY_MAX_FILES=20
PATCH_POLICY_MAX_DIFF_LINES=2000
PATCH_POLICY_ALLOW_WORKFLOW_CHANGES=false
```

## Secret Redaction

Logs, LLM request previews, response previews, sandbox excerpts, artifacts, and PR bodies pass through `SecretRedactor`.

Current patterns cover:

- OpenAI-style `sk-` keys;
- GitHub `ghp_`, `gho_`, `ghu_`, `ghs_`, and `ghr_` tokens;
- AWS access key IDs;
- private key blocks;
- generic token, secret, password, and API key assignments.

Redaction reduces accidental leakage but is not a substitute for least-privilege tokens and isolated runtime environments.

## Sandbox Assumptions

Sandbox execution uses Docker and configurable images, CPU, memory, timeout, and network mode.

Current default:

```env
SANDBOX_NETWORK=bridge
SANDBOX_TIMEOUT_SECONDS=600
SANDBOX_MEMORY_LIMIT=2g
SANDBOX_CPUS=2
```

Do not claim network isolation unless `SANDBOX_NETWORK=none` or equivalent runner isolation is configured.

## Known Limitations

- Audit logs are database records and artifacts, not append-only signed logs.
- The current approval model is configuration-based; a dedicated approval queue is on the roadmap.
- Patch policy is conservative but not a full semantic code safety review.
- Docker sandboxing depends on host configuration and should run on isolated or ephemeral workers for untrusted projects.
