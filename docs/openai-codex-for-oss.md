# OpenAI Codex For OSS Notes

This document keeps application-facing claims honest and tied to repository behavior.

## Project Summary

Maintainer Workbench is a security-first, human-in-the-loop workbench for open-source maintainers. It helps authorized repository owners triage issues, draft minimal patch candidates, run sandbox validation, prepare PR artifacts, and document release or security work.

Repository URL: `https://github.com/x1aodai/MiMo-Maintainer`

## Maintainer Role

`x1aodai` is the primary maintainer of this repository.

## Why This Repository Matters

Many open-source maintainers need help with triage, reproduction planning, patch preparation, PR review, release notes, and security work. Maintainer Workbench focuses on making those workflows repeatable and auditable while keeping repository writes behind maintainer approval.

This repository is application-relevant because it demonstrates an OSS maintenance workflow that can use Codex responsibly: authorized repositories, human review, patch policy checks, secret redaction, sandbox validation, and clear audit artifacts.

## Current Status

- Public MVP repository.
- FastAPI backend and Next.js dashboard.
- Docker sandbox runner.
- GitHub issue collection and optional PR creation path.
- Authorized repository gate.
- Patch policy and risk report.
- Secret redaction for logs, LLM previews, artifacts, and PR bodies.

## Roadmap

See [../ROADMAP.md](../ROADMAP.md).

## How API Credits Will Be Used

API credits should be used only for authorized OSS maintainer workflows:

- issue triage;
- patch planning;
- test generation;
- PR review summaries;
- changelog drafts;
- security-finding triage;
- maintainer-facing explanations.

## Safety Boundaries

- No unauthorized repository scanning, testing, patching, or review.
- No automatic merge.
- No automatic public comments.
- No secret logging.
- No PR creation without maintainer-controlled configuration and review.
- Repository and GitHub event content is treated as untrusted input.

## Application Answers

### Why does this repository qualify? Under 500 characters

Maintainer Workbench is relevant to Codex for OSS because it targets real maintainer work: issue triage, patch planning, sandbox validation, PR artifacts, release notes, and security triage. I am the primary maintainer and am dogfooding it in a public repo with CI, authorization gates, patch policy checks, redaction, and documented security boundaries.

### How will API credits be used? Under 500 characters

API credits will be used only for authorized OSS maintenance: issue triage, reproduction planning, patch planning, test generation, PR review summaries, changelog drafts, security-finding triage, and maintainer explanations. Writes, PRs, public comments, and releases require human approval; unauthorized repositories will not be scanned or tested.

### Additional notes? Under 500 characters

The project is an early MVP, so I am not claiming large adoption metrics. The value is ecosystem-facing: a transparent, safety-first workflow for helping maintainers use Codex on authorized repositories with auditable artifacts, conservative patch policy, secret redaction, and human approval for public actions.
