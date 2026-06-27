# Security Policy

Maintainer Workbench is designed for authorized OSS maintainer workflows. It should not be used to scan, test, patch, or review repositories without owner or maintainer authorization.

## Supported Versions

The project is pre-v1. Security fixes are applied to the default branch until a versioned release process is established.

## Reporting A Vulnerability

Please open a private security advisory or contact the maintainer directly before public disclosure. Include:

- affected component;
- reproduction steps;
- expected impact;
- whether credentials, logs, or generated artifacts are involved;
- suggested mitigation if known.

## Security Boundaries

Core boundaries are documented in [docs/security-boundaries.md](docs/security-boundaries.md) and [docs/threat-model.md](docs/threat-model.md).

The most important rules are:

- clone, patch, test, push, and PR operations require an authorized repository;
- generated patches must pass patch policy before apply;
- logs, LLM previews, artifacts, and PR bodies are redacted;
- public comments, PR creation, and releases require maintainer approval;
- repository and GitHub event content is untrusted input.
