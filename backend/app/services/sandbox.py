from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import docker
import requests
from ..config import get_settings
from .repo_analyzer import RepoAnalysis


@dataclass
class CommandResult:
    command: str
    exit_code: int
    output: str


@dataclass
class TestRunResult:
    passed: bool
    results: list[CommandResult]

    @property
    def combined_output(self) -> str:
        return "\n\n".join(
            f"$ {item.command}\nexit_code={item.exit_code}\n{item.output}" for item in self.results
        )


class SandboxRunner:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = docker.from_env()

    def infer_image(self, analysis: RepoAnalysis) -> str:
        hints = set(analysis.language_hints)
        if "node" in hints or "typescript" in hints or "javascript" in hints:
            return self.settings.sandbox_node_image
        if "go" in hints:
            return self.settings.sandbox_go_image
        if "rust" in hints:
            return self.settings.sandbox_rust_image
        if "python" in hints:
            return self.settings.sandbox_python_image
        return self.settings.sandbox_default_image

    def run_commands(self, repo_path: Path, commands: list[str], analysis: RepoAnalysis) -> TestRunResult:
        image = self.infer_image(analysis)
        results: list[CommandResult] = []
        for command in commands:
            result = self._run_one(repo_path, image, command)
            results.append(result)
            if result.exit_code != 0:
                return TestRunResult(passed=False, results=results)
        return TestRunResult(passed=True, results=results)

    def _host_visible_path(self, repo_path: Path) -> Path:
        if not self.settings.sandbox_host_workspace_dir:
            return repo_path.resolve()
        try:
            rel = repo_path.resolve().relative_to(self.settings.workspace_dir.resolve())
            return (self.settings.sandbox_host_workspace_dir / rel).resolve()
        except ValueError:
            return repo_path.resolve()

    def _run_one(self, repo_path: Path, image: str, command: str) -> CommandResult:
        host_path = self._host_visible_path(repo_path)
        container = self.client.containers.run(
            image=image,
            command=["/bin/sh", "-lc", command],
            working_dir="/workspace",
            volumes={str(host_path): {"bind": "/workspace", "mode": "rw"}},
            network_mode=self.settings.sandbox_network,
            mem_limit=self.settings.sandbox_memory_limit,
            nano_cpus=int(self.settings.sandbox_cpus * 1_000_000_000),
            detach=True,
            remove=False,
        )
        try:
            try:
                wait_result = container.wait(timeout=self.settings.sandbox_timeout_seconds)
                exit_code = int(wait_result.get("StatusCode", 1))
            except requests.exceptions.ReadTimeout:
                container.kill()
                exit_code = 124
            output = container.logs(stdout=True, stderr=True).decode("utf-8", errors="ignore")
        finally:
            try:
                container.remove(force=True)
            except Exception:
                pass
        return CommandResult(command=command, exit_code=exit_code, output=output[-60000:])
