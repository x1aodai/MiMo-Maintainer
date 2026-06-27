# Threat Model

## Scope

This threat model covers Maintainer Workbench task execution for authorized OSS repositories: issue triage, patch candidate generation, sandbox validation, artifact creation, and optional PR preparation.

## Assets

- GitHub tokens and repository permissions.
- LLM API keys and model request content.
- Maintainer workspaces and cloned repositories.
- Patch artifacts, test logs, and task logs.
- Pull request bodies and public comments.

## Trust Boundaries

- Issue bodies, PR descriptions, comments, repository files, logs, and test output are untrusted input.
- LLM output is untrusted until patch policy and human review pass.
- Sandbox commands are untrusted when discovered from repository files.
- GitHub writes require maintainer authorization and least-privilege credentials.

## Threats And Mitigations

| Threat | Risk | Mitigation |
| --- | --- | --- |
| Prompt injection from issues, PRs, comments, or code | Agent follows malicious instructions | Prompt builder labels repository and event context as untrusted input |
| Malicious test commands | Sandbox executes harmful commands | Docker sandbox, timeout, resource limits, authorized repositories only |
| Secret leakage to logs, prompts, dashboard, or PR bodies | Credential disclosure | SecretRedactor on logs, LLM previews, artifacts, and PR bodies |
| Unsafe patch paths | Path traversal or sensitive file edits | PatchPolicy blocks absolute paths, `..`, `.env`, key files, secrets, and workflow changes by default |
| Over-privileged GitHub tokens | Unintended writes | `GITHUB_WRITE_ENABLED=false` by default and least-privilege documentation |
| Network exfiltration from sandbox | Data leaves runner | Configurable Docker network mode, documented limitation of default `bridge` |
| Agent output influencing shell commands | Command injection or unsafe workflow | LLM output is restricted to unified diff JSON, then policy checked before apply |

## Out Of Scope For The MVP

- Full malware detection in repository code.
- Tamper-proof audit logging.
- Complete sandbox escape prevention on shared hosts.
- Automatic public comments without maintainer approval.
- Automatic merges or releases.
