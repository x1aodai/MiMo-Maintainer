from __future__ import annotations

import os
import subprocess
from pathlib import Path

from ..config import get_settings


class GitError(RuntimeError):
    pass


def run_git(args: list[str], cwd: str | Path | None = None, env: dict[str, str] | None = None) -> str:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        env=merged_env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if proc.returncode != 0:
        raise GitError(proc.stdout.strip())
    return proc.stdout.strip()


class GitService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def repo_dir(self, owner: str, repo: str) -> Path:
        safe = f"{owner}__{repo}".replace("/", "__")
        return self.settings.workspace_dir / "repositories" / safe

    def clone_or_update(self, owner: str, repo: str, url: str) -> Path:
        path = self.repo_dir(owner, repo)
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            run_git(["clone", "--depth", "1", url, str(path)])
        else:
            run_git(["fetch", "origin"], cwd=path)
            run_git(["checkout", "--", "."], cwd=path)
            run_git(["clean", "-fd"], cwd=path)
        return path

    def checkout_branch(self, repo_path: Path, branch: str, base_branch: str | None = None) -> None:
        if base_branch:
            run_git(["checkout", base_branch], cwd=repo_path)
            run_git(["pull", "--ff-only", "origin", base_branch], cwd=repo_path)
        run_git(["checkout", "-B", branch], cwd=repo_path)

    def apply_patch(self, repo_path: Path, patch_text: str) -> None:
        patch_file = repo_path / ".mimo.patch"
        patch_file.write_text(patch_text, encoding="utf-8")
        try:
            run_git(["apply", "--whitespace=fix", str(patch_file)], cwd=repo_path)
        finally:
            patch_file.unlink(missing_ok=True)

    def has_changes(self, repo_path: Path) -> bool:
        output = run_git(["status", "--porcelain"], cwd=repo_path)
        return bool(output.strip())

    def changed_paths(self, repo_path: Path) -> list[str]:
        output = run_git(["status", "--porcelain"], cwd=repo_path)
        paths: list[str] = []
        for line in output.splitlines():
            if not line.strip():
                continue
            # Porcelain v1: XY <path> or XY <old> -> <new>
            raw = line[3:]
            if " -> " in raw:
                raw = raw.split(" -> ", 1)[1]
            paths.append(raw.strip())
        return paths

    def _commit_env(self) -> dict[str, str]:
        return {
            "GIT_AUTHOR_NAME": "Maintainer Workbench",
            "GIT_AUTHOR_EMAIL": "maintainer-workbench@example.local",
            "GIT_COMMITTER_NAME": "Maintainer Workbench",
            "GIT_COMMITTER_EMAIL": "maintainer-workbench@example.local",
        }

    def commit_paths(self, repo_path: Path, paths: list[str], message: str) -> str:
        if not paths:
            raise GitError("No paths provided for commit")
        run_git(["add", "--", *paths], cwd=repo_path)
        staged = run_git(["diff", "--cached", "--name-only"], cwd=repo_path)
        if not staged.strip():
            raise GitError("No staged changes to commit")
        run_git(["commit", "-m", message], cwd=repo_path, env=self._commit_env())
        return run_git(["rev-parse", "HEAD"], cwd=repo_path)

    def commit_all(self, repo_path: Path, message: str) -> str:
        run_git(["add", "-A"], cwd=repo_path)
        run_git(["commit", "-m", message], cwd=repo_path, env=self._commit_env())
        return run_git(["rev-parse", "HEAD"], cwd=repo_path)

    def push_branch(self, repo_path: Path, owner: str, repo: str, branch: str) -> None:
        token = self.settings.github_token
        if not token:
            raise GitError("GITHUB_TOKEN is required to push branch")
        push_url = f"https://x-access-token:{token}@github.com/{owner}/{repo}.git"
        run_git(["remote", "set-url", "--push", "origin", push_url], cwd=repo_path)
        run_git(["push", "origin", branch, "--force-with-lease"], cwd=repo_path)

    def diff(self, repo_path: Path) -> str:
        return run_git(["diff", "--stat"], cwd=repo_path) + "\n\n" + run_git(["diff"], cwd=repo_path)
