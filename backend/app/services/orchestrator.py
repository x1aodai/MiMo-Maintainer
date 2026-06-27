from __future__ import annotations

import json
import time
from pathlib import Path

from sqlalchemy.orm import Session

from ..config import get_settings
from ..logging_utils import add_task_log
from ..models import Issue, MaintenanceTask, Repository, TaskStatus
from ..security.authorization import AuthorizationGate
from ..security.secret_redactor import SecretRedactor
from .coding_agent import AgentPatchError, CodingAgent
from .git_ops import GitError, GitService, run_git
from .github_client import GitHubClient
from .repo_analyzer import RepoAnalyzer
from .sandbox import SandboxRunner


def _set_status(db: Session, task: MaintenanceTask, status: TaskStatus | str) -> None:
    task.status = status.value if isinstance(status, TaskStatus) else status
    db.commit()


def _artifact_path(task_id: int, filename: str) -> Path:
    settings = get_settings()
    path = settings.artifacts_dir / f"task-{task_id}"
    path.mkdir(parents=True, exist_ok=True)
    return path / filename


def _artifact_url(task_id: int, filename: str) -> str:
    return f"/api/artifacts/{task_id}/{filename}"


def _commands_from_task(task: MaintenanceTask, analysis) -> list[str]:
    overrides = json.loads(task.override_commands or "[]")
    if overrides:
        return overrides
    commands: list[str] = []
    commands.extend(analysis.install_commands)
    commands.extend(analysis.test_commands)
    commands.extend(analysis.lint_commands)
    commands.extend(analysis.build_commands)
    return commands or ["echo 'No test command detected; patch will be marked ready without executing tests.'"]


def run_maintenance_task(db: Session, task_id: int) -> None:
    settings = get_settings()
    started = time.perf_counter()
    task = db.get(MaintenanceTask, task_id)
    if not task:
        return
    repo = db.get(Repository, task.repo_id)
    issue = db.get(Issue, task.issue_id)
    if not repo or not issue:
        task.status = TaskStatus.FAILED.value
        task.latest_log = "Repository or issue not found"
        db.commit()
        return

    git = GitService()
    analyzer = RepoAnalyzer()
    agent = CodingAgent()
    redactor = SecretRedactor()
    sandbox = None
    retry_log: str | None = None

    try:
        auth_decision = AuthorizationGate().ensure_authorized(repo.owner, repo.name)
        _set_status(db, task, TaskStatus.COLLECTING)
        add_task_log(db, task.id, f"Repository authorization passed for {auth_decision.repo}: {auth_decision.reason}")
        add_task_log(db, task.id, f"Cloning/updating authorized repository {repo.url}")
        repo_path = git.clone_or_update(repo.owner, repo.name, repo.url)
        repo.local_path = str(repo_path)
        db.commit()

        base_branch = settings.github_default_base_branch or repo.default_branch
        branch = f"mimo/issue-{issue.github_issue_number}-{task.id}"
        task.branch_name = branch
        db.commit()
        git.checkout_branch(repo_path, branch=branch, base_branch=base_branch)

        _set_status(db, task, TaskStatus.ANALYZING)
        add_task_log(db, task.id, "Analyzing repository README, dependency files, tree and relevant context files")
        analysis = analyzer.analyze(repo_path, issue_text=f"{issue.title}\n{issue.body or ''}")
        analysis_filename = "analysis.json"
        analysis_path = _artifact_path(task.id, analysis_filename)
        analysis_path.write_text(
            redactor.redact(json.dumps(analysis.to_dict(), ensure_ascii=False, indent=2)),
            encoding="utf-8",
        )
        add_task_log(
            db, task.id, f"Repo analysis saved: {analysis_path}", artifact_url=_artifact_url(task.id, analysis_filename)
        )

        commands = _commands_from_task(task, analysis)
        add_task_log(db, task.id, "Detected commands: " + " && ".join(commands))

        for attempt in range(1, settings.max_repair_attempts + 1):
            task.attempts = attempt
            db.commit()

            _set_status(db, task, TaskStatus.CODING if attempt == 1 else TaskStatus.RETRYING)
            add_task_log(db, task.id, f"Coding agent generating patch candidate, attempt {attempt}")
            patch_text, patch_meta = agent.generate_and_apply_patch(
                db=db,
                task_id=task.id,
                repo_path=repo_path,
                issue=issue,
                analysis=analysis,
                retry_log=retry_log,
            )
            patch_filename = f"attempt-{attempt}.patch"
            patch_path = _artifact_path(task.id, patch_filename)
            patch_path.write_text(redactor.redact(patch_text), encoding="utf-8")
            task.patch_path = _artifact_url(task.id, patch_filename)
            db.commit()
            add_task_log(db, task.id, f"Patch applied: {patch_path}", artifact_url=task.patch_path)

            risk_report = patch_meta.get("risk_report")
            if risk_report:
                _set_status(db, task, TaskStatus.POLICY_CHECKING)
                risk_filename = f"attempt-{attempt}-risk-report.json"
                risk_path = _artifact_path(task.id, risk_filename)
                risk_path.write_text(json.dumps(risk_report, ensure_ascii=False, indent=2), encoding="utf-8")
                add_task_log(
                    db,
                    task.id,
                    f"Patch policy passed; risk report saved: {risk_path}",
                    artifact_url=_artifact_url(task.id, risk_filename),
                )

            if not git.has_changes(repo_path):
                raise AgentPatchError("Patch applied but produced no repository changes")
            patch_changed_paths = git.changed_paths(repo_path)
            add_task_log(db, task.id, "Patch changed paths: " + ", ".join(patch_changed_paths))

            _set_status(db, task, TaskStatus.TESTING)
            add_task_log(db, task.id, "Running commands in Docker sandbox")
            sandbox = sandbox or SandboxRunner()
            result = sandbox.run_commands(repo_path, commands, analysis)
            log_filename = f"attempt-{attempt}-test.log"
            log_path = _artifact_path(task.id, log_filename)
            log_path.write_text(redactor.redact(result.combined_output), encoding="utf-8")
            task.test_result = "passed" if result.passed else "failed"
            db.commit()
            add_task_log(
                db,
                task.id,
                f"Test result: {task.test_result}; log saved: {log_path}",
                artifact_url=_artifact_url(task.id, log_filename),
            )

            if result.passed:
                message = (
                    f"fix: resolve issue #{issue.github_issue_number}\n\n"
                    f"Generated by Maintainer Workbench task {task.id}."
                )
                task.commit_sha = git.commit_paths(repo_path, patch_changed_paths, message)
                db.commit()
                add_task_log(db, task.id, f"Commit created: {task.commit_sha}")

                should_create_pr = task.create_pr and settings.github_write_enabled
                if should_create_pr:
                    git.push_branch(repo_path, repo.owner, repo.name, branch)
                    add_task_log(db, task.id, f"Branch pushed: {branch}")
                    pr_body = _build_pr_body(task, issue, patch_meta, result.combined_output)
                    github = GitHubClient()
                    pr = github.create_pull_request(
                        owner=repo.owner,
                        repo=repo.name,
                        title=f"Fix #{issue.github_issue_number}: {issue.title[:120]}",
                        head=branch,
                        base=base_branch or "main",
                        body=pr_body,
                    )
                    task.pr_url = pr.get("html_url")
                    _set_status(db, task, TaskStatus.PR_CREATED)
                    add_task_log(db, task.id, f"Pull request created: {task.pr_url}")
                else:
                    _set_status(db, task, TaskStatus.PATCH_READY)
                    if task.create_pr and not settings.github_write_enabled:
                        add_task_log(
                            db, task.id, "PR creation skipped because GITHUB_WRITE_ENABLED=false", level="warning"
                        )
                    else:
                        add_task_log(db, task.id, "Patch ready; PR creation was not requested")
                break

            retry_log = result.combined_output
            run_git(["checkout", "--", "."], cwd=repo_path)
            run_git(["clean", "-fd"], cwd=repo_path)
        else:
            _set_status(db, task, TaskStatus.FAILED)
            add_task_log(db, task.id, "All repair attempts failed", level="error")

    except (PermissionError, AgentPatchError, GitError, RuntimeError, Exception) as exc:
        _set_status(db, task, TaskStatus.FAILED)
        add_task_log(db, task.id, f"Task failed: {type(exc).__name__}: {exc}", level="error")
    finally:
        task.elapsed_ms += int((time.perf_counter() - started) * 1000)
        db.commit()


def _build_pr_body(task: MaintenanceTask, issue: Issue, patch_meta: dict, test_log: str) -> str:
    redactor = SecretRedactor()
    summary = redactor.redact(patch_meta.get("summary") or "Patch candidate generated by Maintainer Workbench.")
    test_plan = patch_meta.get("test_plan") or []
    risk_report = patch_meta.get("risk_report") or {}
    return f"""
## Summary

{summary}

## Linked Issue

Closes #{issue.github_issue_number}

## Test Plan

{chr(10).join(f'- {redactor.redact(item)}' for item in test_plan) if test_plan else '- See sandbox logs'}

## Maintainer Workbench Metadata

- Task ID: {task.id}
- Attempts: {task.attempts}
- Prompt tokens: {task.prompt_tokens}
- Completion tokens: {task.completion_tokens}
- Patch artifact: {task.patch_path}
- Risk report: {"blocked" if risk_report.get("blocked") else "passed"}

## Latest sandbox output excerpt

```txt
{redactor.redact(test_log[-4000:])}
```
""".strip()
