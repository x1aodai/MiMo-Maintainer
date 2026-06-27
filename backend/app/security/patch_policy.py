from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import PurePosixPath

from .secret_redactor import SecretRedactor


@dataclass(frozen=True)
class PolicyViolation:
    code: str
    message: str
    path: str | None = None


@dataclass(frozen=True)
class RiskReport:
    changed_paths: list[str]
    diff_lines: int
    violations: list[PolicyViolation]

    @property
    def blocked(self) -> bool:
        return bool(self.violations)

    def raise_if_blocked(self) -> None:
        if not self.blocked:
            return
        details = "; ".join(
            f"{item.code}: {item.message}" + (f" ({item.path})" if item.path else "") for item in self.violations
        )
        raise PatchPolicyError(details)

    def to_dict(self) -> dict:
        return {
            "changed_paths": self.changed_paths,
            "diff_lines": self.diff_lines,
            "blocked": self.blocked,
            "violations": [item.__dict__ for item in self.violations],
        }


class PatchPolicyError(RuntimeError):
    pass


class PatchPolicy:
    """Validates generated patches before they are applied to a repository."""

    def __init__(
        self,
        max_files: int | None = None,
        max_diff_lines: int | None = None,
        allow_workflow_changes: bool | None = None,
        redactor: SecretRedactor | None = None,
    ) -> None:
        settings = None
        if max_files is None and max_diff_lines is None and allow_workflow_changes is None:
            from ..config import get_settings

            settings = get_settings()
        self.max_files = max_files or (settings.patch_policy_max_files if settings else 20)
        self.max_diff_lines = max_diff_lines or (settings.patch_policy_max_diff_lines if settings else 2000)
        self.allow_workflow_changes = (
            settings.patch_policy_allow_workflow_changes
            if allow_workflow_changes is None and settings
            else allow_workflow_changes
        )
        self.redactor = redactor or SecretRedactor()

    def evaluate_patch(self, patch_text: str) -> RiskReport:
        paths = sorted(self._extract_paths(patch_text))
        diff_lines = self._count_diff_lines(patch_text)
        violations: list[PolicyViolation] = []

        if len(paths) > self.max_files:
            violations.append(
                PolicyViolation(
                    code="too_many_files",
                    message=f"patch changes {len(paths)} files; limit is {self.max_files}",
                )
            )
        if diff_lines > self.max_diff_lines:
            violations.append(
                PolicyViolation(
                    code="too_many_diff_lines",
                    message=f"patch changes {diff_lines} diff lines; limit is {self.max_diff_lines}",
                )
            )

        for path in paths:
            violations.extend(self._path_violations(path))

        if self.redactor.contains_secret(patch_text):
            violations.append(
                PolicyViolation(
                    code="possible_secret",
                    message="patch text contains a token, key, password, or private key pattern",
                )
            )

        return RiskReport(changed_paths=paths, diff_lines=diff_lines, violations=violations)

    def _path_violations(self, path: str) -> list[PolicyViolation]:
        violations: list[PolicyViolation] = []
        normalized = path.replace("\\", "/").strip()
        parts = PurePosixPath(normalized).parts
        lower_path = normalized.lower()
        name = PurePosixPath(normalized).name.lower()

        if normalized.startswith("/") or re.match(r"^[a-zA-Z]:/", normalized):
            violations.append(PolicyViolation("absolute_path", "absolute paths are not allowed", path))
        if ".." in parts:
            violations.append(PolicyViolation("path_traversal", "parent-directory traversal is not allowed", path))
        if self._is_sensitive_path(lower_path, name):
            violations.append(PolicyViolation("sensitive_path", "sensitive credential paths cannot be changed", path))
        if lower_path.startswith(".github/workflows/") and not self.allow_workflow_changes:
            violations.append(
                PolicyViolation(
                    "workflow_change",
                    "workflow changes are blocked unless PATCH_POLICY_ALLOW_WORKFLOW_CHANGES=true",
                    path,
                )
            )
        return violations

    @staticmethod
    def _is_sensitive_path(lower_path: str, name: str) -> bool:
        return (
            name == ".env"
            or name.startswith(".env.")
            or name.endswith((".pem", ".key", ".p12", ".pfx"))
            or "/secrets/" in lower_path
            or lower_path.startswith("secrets/")
            or "/.ssh/" in lower_path
            or lower_path.startswith(".ssh/")
        )

    @staticmethod
    def _extract_paths(patch_text: str) -> set[str]:
        paths: set[str] = set()
        for line in patch_text.splitlines():
            if line.startswith("diff --git "):
                parts = line.split()
                if len(parts) >= 4:
                    paths.add(PatchPolicy._strip_diff_prefix(parts[3]))
            elif line.startswith(("+++ ", "--- ")):
                raw = line[4:].strip()
                if raw != "/dev/null":
                    paths.add(PatchPolicy._strip_diff_prefix(raw))
        return {path for path in paths if path}

    @staticmethod
    def _strip_diff_prefix(path: str) -> str:
        if path.startswith(("a/", "b/")):
            return path[2:]
        return path

    @staticmethod
    def _count_diff_lines(patch_text: str) -> int:
        count = 0
        for line in patch_text.splitlines():
            if line.startswith(("+++", "---")):
                continue
            if line.startswith(("+", "-")):
                count += 1
        return count
