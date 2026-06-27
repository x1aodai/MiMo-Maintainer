# Maintainer Workflows

## Issue Triage

1. Maintainer provides a repository URL.
2. Maintainer Workbench collects public issue metadata.
3. Maintainer chooses an issue and confirms the repository is authorized.
4. The system analyzes README, dependency files, and relevant source context.
5. The output becomes an auditable task record.

## Patch Candidate

1. The coding agent receives untrusted issue and repository context.
2. It returns strict JSON with a summary, file list, unified diff, and test plan.
3. PatchPolicy evaluates the diff before apply.
4. A risk report is written for maintainer review.

## Sandbox Validation

1. Repository commands are detected from project files or provided by the maintainer.
2. Docker runs install, test, lint, and build commands with configured limits.
3. Test logs are redacted and stored as artifacts.
4. Failed attempts can be retried with the failure log as untrusted diagnostic input.

## PR Preparation

1. If sandbox validation passes, the system can create a local commit.
2. Branch push and PR creation require `create_pr=true` and `GITHUB_WRITE_ENABLED=true`.
3. The generated PR body includes redacted summary, test plan, task metadata, risk report status, and sandbox excerpt.
4. Maintainers review artifacts before enabling or approving writes.

## Release Notes

Release-note drafting is on the roadmap. The intended workflow is to summarize merged PRs and maintainer-selected changes, then require human review before release publication.
